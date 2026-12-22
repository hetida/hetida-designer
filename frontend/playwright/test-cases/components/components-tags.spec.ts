import { expect, test } from '../fixtures/fixture';

const category = 'Test';
const versionTag = '0.1.0';
const tagInput = 'tag-input-copy-transformation-dialog';
const tagChips = 'tag-copy-transformation-dialog';

const namesAndTags = (browserName: string, retry: number) => {
  const suffix = `${browserName} ${retry}`;
  return {
    edited: `Test edit tags ${suffix}`,
    other: `Test edit tags other ${suffix}`,
    copy: `Test edit tags copy ${suffix}`,
    // no existing tag may contain them, since the suggestions are compared
    usedTag: `Prüfung-${browserName}-${retry}`,
    newTag: `New-${browserName}-${retry}`
  };
};

test('Edit the tags of a draft component with auto-completion', async ({
  page,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const { edited, other, usedTag, newTag } = namesAndTags(
    browserName,
    testInfo.retry
  );
  const component = {
    category,
    description: 'Has tags',
    versionTag,
    inputs: [] as never[],
    outputs: [] as never[],
    functionBody: 'return {}',
    documentation: ''
  };
  await backendApi.createComponent({
    ...component,
    name: other,
    tags: [usedTag]
  });
  const id = await backendApi.createComponent({
    ...component,
    name: edited,
    tags: ['Old']
  });
  await page.evaluate(() => document.fonts.ready);
  await page.goto(`home?id=${id}`);

  // Act
  await hetidaDesigner.clickIconInToolbar('Edit');
  const dialog = page.locator('mat-dialog-container');
  await expect(dialog.getByTestId(tagChips)).toHaveText(['Old']);
  await dialog.getByRole('button', { name: 'remove Old' }).click();

  // a suggestion is found by a part of it in lower case
  const input = dialog.getByTestId(tagInput);
  await input.click();
  await input.pressSequentially(usedTag.slice(1).toLowerCase());
  await page.getByRole('option', { name: usedTag, exact: true }).click();
  await expect(dialog.getByTestId(tagChips)).toHaveText([usedTag]);

  // the reserved tag is refused
  await input.pressSequentially('base');
  await input.press('Enter');
  await expect(dialog.getByRole('alert')).toContainText('"base" is reserved');
  await hetidaDesigner.clickByTestId('save details-copy-transformation-dialog');
  await expect(dialog).toBeVisible();

  // a new tag is also saved without pressing enter
  await input.press('Control+a');
  await input.pressSequentially(newTag);
  await expect(
    page.getByRole('option', { name: `Add new tag "${newTag}"` })
  ).toBeVisible();
  await hetidaDesigner.clickByTestId('save details-copy-transformation-dialog');
  await expect(dialog).toHaveCount(0);

  // Assert
  await expect
    .poll(async () => (await backendApi.getTransformation(id)).tags)
    .toEqual([newTag, usedTag]);
  await hetidaDesigner.clickIconInToolbar('Edit');
  await expect(dialog.getByTestId(tagChips)).toHaveText([newTag, usedTag]);
});

test('Base components can only be copied, and their copies are no base components', async ({
  page,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const { copy } = namesAndTags(browserName, testInfo.retry);
  const [base] = await backendApi.findTransformationsByName('Pass Through');
  expect(base.tags).toEqual(['base']);
  await page.evaluate(() => document.fonts.ready);
  await page.goto(`home?id=${base.id}`);

  // Assert
  const newRevision = page.locator('hd-toolbar mat-icon', {
    hasText: 'plus_one'
  });
  await expect(newRevision).toHaveClass(/disabled/);
  await expect(newRevision).toHaveAttribute('title', /Use Copy/);
  await hetidaDesigner.clickIconInToolbar('Edit');
  const dialog = page.locator('mat-dialog-container');
  await expect(dialog.getByTestId(tagChips)).toHaveText(['base']);
  await expect(dialog.getByTestId(tagInput)).toBeDisabled();
  await hetidaDesigner.clickByTestId('cancel-copy-transformation-dialog');
  await expect(dialog).toHaveCount(0);

  // Act
  await hetidaDesigner.clickIconInToolbar('Copy');
  await hetidaDesigner.typeInInputById('name', copy);
  await expect(dialog.getByTestId(tagChips)).toHaveCount(0);
  await hetidaDesigner.clickByTestId(
    'copy component-copy-transformation-dialog'
  );

  // Assert
  await expect
    .poll(async () =>
      (await backendApi.findTransformationsByName(copy)).map(({ tags }) => tags)
    )
    .toEqual([[]]);
});

test.afterEach(async ({ backendApi, browserName }, testInfo) => {
  const { edited, other, copy } = namesAndTags(browserName, testInfo.retry);
  for (const name of [edited, other, copy]) {
    await backendApi.deleteTransformationsByName(name);
  }
});
