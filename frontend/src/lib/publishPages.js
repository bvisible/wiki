//// Neoffice — added file (no upstream equivalent): the pages the « Publish several pages » window lists and changes.
//// contract `publish-several-pages` of NEOFFICE_FORK_MARKERS.md. Remove with PublishPagesDialog.vue.

/** The pages and links under `parentKey` (the whole space without it), in the order of the tree. */
export function publishableRows(tree, parentKey = null) {
	return tree
		.pages(parentKey)
		.filter((record) => !record.isGroup && !record.isDeleted)
		.map((record) => ({
			key: record.docKey,
			title: record.title,
			isExternalLink: record.isExternalLink,
			isPublished: record.isPublished,
			trail: (tree.trail(record.docKey) || [])
				.slice(0, -1)
				.map((group) => group.title),
		}));
}

/** The rows the window shows: `state` is 'all', 'published' or 'unpublished', `text` a part of the title or of a group. */
export function filterRows(rows, { state = 'all', text = '' } = {}) {
	const wanted = plain(text);
	return rows.filter(
		(row) =>
			(state === 'all' || row.isPublished === (state === 'published')) &&
			(!wanted || plain([...row.trail, row.title].join(' ')).includes(wanted)),
	);
}

/** Of the ticked pages, those that are not yet what is asked for. */
export function keysToChange(rows, ticked, publish) {
	return rows
		.filter((row) => ticked.has(row.key) && row.isPublished !== publish)
		.map((row) => row.key);
}

function plain(text) {
	return text
		.normalize('NFD')
		.replace(/\p{Diacritic}/gu, '')
		.toLowerCase()
		.trim();
}
