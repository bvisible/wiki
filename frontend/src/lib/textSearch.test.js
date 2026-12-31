//// Neoffice — added file (no upstream equivalent).
import { describe, expect, test } from 'vitest';

import { excerptSegments } from './textSearch.js';

describe('excerptSegments', () => {
	test('gives the marked words and the text between them, in order', () => {
		expect(
			excerptSegments('...une <mark>note</mark> de <mark>crédit</mark> est'),
		).toEqual([
			{ text: '...une ', matched: false },
			{ text: 'note', matched: true },
			{ text: ' de ', matched: false },
			{ text: 'crédit', matched: true },
			{ text: ' est', matched: false },
		]);
	});

	test('leaves any other tag as the text it is', () => {
		expect(excerptSegments('<img src=x> et <mark>mot</mark>')).toEqual([
			{ text: '<img src=x> et ', matched: false },
			{ text: 'mot', matched: true },
		]);
	});

	test('has nothing to show for an empty excerpt', () => {
		expect(excerptSegments(null)).toEqual([]);
	});
});
