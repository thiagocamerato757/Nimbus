import { test, expect } from '@playwright/test';

// Parent: developer decisions (2026-11-29, ADR-0009 amendment). After a rules
// update the UI summarizes Acknowledgements that no longer apply, with the cause
// when known and Replays labelled as such; dismissing clears the list. The list is
// mocked: building one needs a database written under an earlier rules version.
test('summarizes Acknowledgements that no longer apply and dismisses the list', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Team A name', { exact: true }).fill('Lapsed North');
  await page.getByLabel('Team B name', { exact: true }).fill('Lapsed South');
  await page.getByRole('button', { name: 'Create Series', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Lapsed North vs Lapsed South', exact: true })).toBeVisible();
  const created = (await (await page.request.get('/api/series')).json() as { id: string; teams: { name: string }[] }[])
    .find(s => s.teams[0].name === 'Lapsed North')!;
  let dismissed = false;
  const reason = { category: 'other', note: 'Referee' };
  await page.route('**/api/lapsed-acknowledgements', route => route.fulfill({ json: dismissed ? [] : [
    { series_id: created.id, game_id: 'g', game_number: 3, replay: true, turn_index: 4,
      rule: 'duplicate_character', reason, cause: 'rules_update', violation_fingerprint: 'a' },
    { series_id: 'unknown', game_id: 'h', game_number: 1, replay: false, turn_index: 6,
      rule: 'disabled_character', reason, cause: 'correction', violation_fingerprint: 'b' },
  ] }));
  await page.route('**/api/lapsed-acknowledgements/dismiss', route => {
    dismissed = true;
    return route.fulfill({ json: [], headers: { 'x-nimbus-version': '1' } });
  });
  await page.reload();
  const list = page.getByRole('status', { name: 'Acknowledgements that no longer apply', exact: true });
  await expect(list.getByRole('listitem').nth(0)).toContainText('Lapsed North vs Lapsed South · Game 3 (replay) · turn 5');
  await expect(list.getByRole('listitem').nth(0)).toContainText('cause: rules update');
  await expect(list.getByRole('listitem').nth(1)).toContainText('Game 1 · turn 7');
  await expect(list.getByRole('listitem').nth(1)).toContainText('cause: correction');
  await list.getByRole('button', { name: 'Dismiss this list', exact: true }).click();
  await expect(list).toHaveCount(0);
  expect(dismissed).toBe(true);
  await page.reload();
  await expect(page.getByTestId('lapsed-acknowledgements')).toHaveCount(0);
});
