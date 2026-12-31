<!-- //// Neoffice — added file (no upstream equivalent). Under the page titles that match, the pages whose TEXT holds the
     words, with the sentence around them. contract `editor-text-search` of NEOFFICE_FORK_MARKERS.md: our editor had it
     (4e95c05b), the 3.0.0 merge rewrote the list of pages and it went out with the old one. -->
<template>
	<section :aria-label="__('In the text')">
		<h3 class="px-1.5 pb-1 pt-3 text-sm text-ink-gray-5">{{ __('In the text') }}</h3>
		<RouterLink
			v-for="page in results"
			:key="page.name"
			replace
			:to="{ name: 'SpacePage', params: { spaceId, pageId: page.name } }"
			class="block rounded-4 px-1.5 py-1.5 hover:bg-surface-gray-2 focus-visible:bg-surface-gray-2"
			:class="{ 'bg-surface-gray-3': page.name === selectedPageId }"
			data-testid="text-search-result"
		>
			<span class="flex items-center gap-1.5">
				<span class="lucide-file-text size-4 shrink-0 text-ink-gray-5" aria-hidden="true" />
				<span class="min-w-0 flex-1 truncate text-sm text-ink-gray-8">{{ page.title }}</span>
				<span
					v-if="!page.is_published"
					class="lucide-eye-off size-3.5 shrink-0 text-ink-gray-4"
					:title="__('Unpublished')"
					:aria-label="__('Unpublished')"
					role="img"
				/>
			</span>
			<span class="mt-0.5 line-clamp-3 ps-[22px] text-xs text-ink-gray-5">
				<template v-for="(segment, i) in excerptSegments(page.excerpt)" :key="i"><mark v-if="segment.matched" class="bg-surface-amber-2 text-ink-gray-9 rounded-1">{{ segment.text }}</mark><template v-else>{{ segment.text }}</template></template>
			</span>
		</RouterLink>
		<p v-if="!results.length" class="px-1.5 py-1 text-sm text-ink-gray-5" role="status">
			{{ loading ? __('Searching…') : __('No text matches "{0}"', [query]) }}
		</p>
	</section>
</template>

<script setup>
import { excerptSegments } from '@/lib/textSearch';

defineProps({
	results: { type: Array, required: true },
	loading: { type: Boolean, default: false },
	query: { type: String, required: true },
	spaceId: { type: String, required: true },
	selectedPageId: { type: String, default: null },
});
</script>
