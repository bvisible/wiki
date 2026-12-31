//// Neoffice — added file (no upstream equivalent). contract `editor-text-search` of NEOFFICE_FORK_MARKERS.md: the 3.0.0
//// merge took away the box that searched the text of the pages from the editor. Used by the tree and by the palette.
import { watchDebounced } from '@vueuse/core';
import { call } from 'frappe-ui';
import { ref, toValue, watch } from 'vue';

import { MIN_TEXT_QUERY } from '@/lib/textSearch';

/** Pages whose text holds the words of `query`; `space` narrows the search to one space. */
export function useTextSearch(query, space = null) {
	const results = ref([]);
	const loading = ref(false);
	let latest = 0;

	const typed = () => (toValue(query) || '').trim();

	watch(
		() => [typed(), toValue(space)],
		([text]) => {
			latest++;
			loading.value = text.length >= MIN_TEXT_QUERY;
			if (!loading.value) results.value = [];
		},
	);

	watchDebounced(
		() => [typed(), toValue(space)],
		async ([text, spaceName]) => {
			if (text.length < MIN_TEXT_QUERY) return;
			const request = latest;
			let found = [];
			try {
				found = await call('wiki.api.text_search.search_text', {
					query: text,
					space: spaceName || undefined,
				});
			} catch (error) {
				console.error('Text search failed', error);
			}
			// A slower answer to an earlier word must not replace this one.
			if (request !== latest) return;
			results.value = found || [];
			loading.value = false;
		},
		{ debounce: 300 },
	);

	return { results, loading };
}
