//// Neoffice — added file (no upstream equivalent): the address of a change request's preview, drawn by the reader itself
//// (wiki_change_request/draft_preview.py). Remove with it.

/** The page of the change request as a client will see it. Without `docKey`: its first changed page. */
export function draftPreviewUrl(changeRequest, docKey) {
	if (!changeRequest) return null;
	const url = `/wiki-preview/${encodeURIComponent(changeRequest)}`;
	return docKey ? `${url}?page=${encodeURIComponent(docKey)}` : url;
}

/** Whether one side of the review is a page a reader opens: not a folder, a link, or a page being removed. */
export function hasPreview(page) {
	return Boolean(page?.head && !page.is_group && !page.is_external_link);
}
