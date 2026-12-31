//// Neoffice — added file (no upstream equivalent).
import { describe, expect, test } from 'vitest';

import { createTreeModel } from '../stores/draftWorkspace/treeModel.js';
import { filterRows, keysToChange, publishableRows } from './publishPages.js';

function space() {
	const tree = createTreeModel();
	tree.applyServerTree({
		root_key: 'root',
		children: [
			{
				doc_key: 'sales',
				title: 'Ventes',
				is_group: 1,
				is_published: 1,
				children: [
					{ doc_key: 'quote', title: 'Créer un devis', is_published: 1 },
					{ doc_key: 'invoice', title: 'Facturer', is_published: 0 },
					{ doc_key: 'old', title: 'Ancien', is_published: 1, is_deleted: 1 },
				],
			},
			{ doc_key: 'home', title: 'Accueil', is_published: 0 },
			{
				doc_key: 'site',
				title: 'Notre site',
				is_external_link: 1,
				is_published: 1,
			},
		],
	});
	return tree;
}

const keys = (rows) => rows.map((row) => row.key);

describe('publishableRows', () => {
	test('lists pages and links in tree order, without the groups and what is deleted', () => {
		expect(keys(publishableRows(space()))).toEqual([
			'quote',
			'invoice',
			'home',
			'site',
		]);
	});

	test('names the groups above a page', () => {
		const [quote, , home] = publishableRows(space());
		expect(quote.trail).toEqual(['Ventes']);
		expect(home.trail).toEqual([]);
	});

	test('keeps to the group it was opened from', () => {
		expect(keys(publishableRows(space(), 'sales'))).toEqual([
			'quote',
			'invoice',
		]);
	});
});

describe('filterRows', () => {
	test('by state', () => {
		const rows = publishableRows(space());
		expect(keys(filterRows(rows, { state: 'unpublished' }))).toEqual([
			'invoice',
			'home',
		]);
		expect(keys(filterRows(rows, { state: 'published' }))).toEqual([
			'quote',
			'site',
		]);
	});

	test('by a word of the title or of its group, accents and capitals aside', () => {
		const rows = publishableRows(space());
		expect(keys(filterRows(rows, { text: 'CREER' }))).toEqual(['quote']);
		expect(keys(filterRows(rows, { text: 'ventes' }))).toEqual([
			'quote',
			'invoice',
		]);
	});
});

describe('keysToChange', () => {
	test('leaves out the pages that already are what is asked for', () => {
		const rows = publishableRows(space());
		const ticked = new Set(['quote', 'invoice', 'home']);
		expect(keysToChange(rows, ticked, true)).toEqual(['invoice', 'home']);
		expect(keysToChange(rows, ticked, false)).toEqual(['quote']);
	});
});
