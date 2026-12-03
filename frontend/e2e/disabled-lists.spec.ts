import { test, expect } from '@playwright/test';

// Parent: #16 AC ("The Disabled List is set at Series creation and can be edited
// afterwards") and BS-015 ("Editing the Workspace list leaves existing Series unchanged").
// The Workspace list pre-fills the new Series' own list; editing that list at
// creation does not change the Workspace list or future Series.
test('sets a Series Disabled List at creation without changing future Series', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Title profile').selectOption('synthetic-deadlock');
  const workspaceList = page.getByRole('region', { name: 'Workspace Disabled List', exact: true })
    .getByRole('listbox', { name: 'Disabled Characters', exact: true });
  const seriesList = page.getByRole('listbox', { name: 'Disabled List for this Series', exact: true });
  await workspaceList.selectOption(['lantern']);
  await page.getByRole('button', { name: 'Save Disabled List', exact: true }).click();
  await expect(seriesList).toHaveValues(['lantern']);
  await seriesList.selectOption(['clockwork']);
  await expect(workspaceList).toHaveValues(['lantern']);
  await page.getByLabel('Team A name', { exact: true }).fill('Disabled North');
  await page.getByLabel('Team B name', { exact: true }).fill('Disabled South');
  await page.getByRole('button', { name: 'Create Series', exact: true }).click();
  const settings = page.getByRole('region', { name: 'Series rule settings', exact: true });
  await expect(settings.getByRole('listbox', { name: 'Disabled Characters', exact: true })).toHaveValues(['clockwork']);
  await page.getByRole('button', { name: 'New Series', exact: true }).click();
  await page.getByLabel('Title profile').selectOption('synthetic-deadlock');
  await expect(workspaceList).toHaveValues(['lantern']);
  await expect(seriesList).toHaveValues(['lantern']);
  // Leave the shared browser Workspace as other journeys expect it.
  await workspaceList.selectOption([]);
  await page.getByRole('button', { name: 'Save Disabled List', exact: true }).click();
  await expect(seriesList).toHaveValues([]);
});
