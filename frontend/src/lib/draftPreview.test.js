//// Neoffice — added file (no upstream equivalent): the tests of draftPreview.js.
import { expect, test } from 'vitest';
import { draftPreviewUrl, hasPreview } from './draftPreview.js';

test('opens a page of the change request, or its first changed page', () => {
	expect(draftPreviewUrl('067u6de3b0', 'k1')).toBe(
		'/wiki-preview/067u6de3b0?page=k1',
	);
	expect(draftPreviewUrl('067u6de3b0')).toBe('/wiki-preview/067u6de3b0');
	expect(draftPreviewUrl(undefined, 'k1')).toBeNull();
});

test('a folder, a link and a removed page have no preview', () => {
	expect(hasPreview({ head: { title: 'A' } })).toBe(true);
	expect(hasPreview({ head: null, base: { title: 'A' } })).toBe(false);
	expect(hasPreview({ head: { title: 'A' }, is_group: 1 })).toBe(false);
	expect(hasPreview({ head: { title: 'A' }, is_external_link: 1 })).toBe(false);
});
