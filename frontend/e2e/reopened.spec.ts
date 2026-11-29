import { test, expect } from '@playwright/test';

// Parent: developer decision (2026-11-29, ADR-0009 amendment). When a rules update
// reopens stored Acknowledgements, the UI shows a one-time list of what reopened;
// dismissing it clears the list. The list is mocked here: building a reopened
// Acknowledgement needs a database written under an earlier rules version.
test('shows the one-time list of reopened Acknowledgements and dismisses it', async ({ page }) => {
  let dismissed = false;
  await page.route('**/api/reopened-acknowledgements', route => route.fulfill({ json: dismissed ? [] : [{
    series_id: 's', series_label: 'Reopen North vs Reopen South', game_id: 'g', game_number: 1,
    turn_index: 9, rule: 'duplicate_character', reason: { category: 'other', note: 'Referee' },
  }] }));
  await page.route('**/api/reopened-acknowledgements/dismiss', route => {
    dismissed = true;
    return route.fulfill({ json: [], headers: { 'x-nimbus-version': '1' } });
  });
  await page.goto('/');
  const list = page.getByRole('status', { name: 'Acknowledgements reopened by a rules update', exact: true });
  await expect(list).toContainText('Reopen North vs Reopen South · Game 1 · turn 10');
  await expect(list).toContainText('Referee');
  await list.getByRole('button', { name: 'Dismiss this list', exact: true }).click();
  await expect(list).toHaveCount(0);
  expect(dismissed).toBe(true);
  await page.reload();
  await expect(page.getByTestId('reopened-acknowledgements')).toHaveCount(0);
});
