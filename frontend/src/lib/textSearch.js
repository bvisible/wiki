//// Neoffice — added file (no upstream equivalent): what the editor's search in the text of the pages needs on this side
//// (server: wiki/api/text_search.py). contract `editor-text-search` of NEOFFICE_FORK_MARKERS.md. Remove with it.

export const MIN_TEXT_QUERY = 2;

/** « a <mark>word</mark> » -> [{ text, matched }], so that an excerpt is drawn as text and never as HTML. */
export function excerptSegments(excerpt) {
	return String(excerpt ?? '')
		.split(/(<mark>[^<]*<\/mark>)/)
		.filter(Boolean)
		.map((part) => {
			const marked = part.match(/^<mark>([^<]*)<\/mark>$/);
			return marked
				? { text: marked[1], matched: true }
				: { text: part, matched: false };
		});
}
