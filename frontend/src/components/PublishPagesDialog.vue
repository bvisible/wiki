<!-- //// Neoffice — added file (no upstream equivalent). Every page of the space with its state, ticked and published (or
     unpublished) together. We had the state of each page in a table and the change in bulk in wiki v2 (2835dcf4,
     b3bd1d51); v3 publishes one page at a time, from its own menu, and 24 drafts meant 24 menus. contract `publish-several-pages` of NEOFFICE_FORK_MARKERS.md. -->
<template>
	<Dialog v-model:open="open" size="2xl" :title="__('Publish or unpublish several pages')">
		<template #default>
			<div class="flex flex-col gap-3">
				<div class="flex flex-wrap items-center justify-between gap-3">
					<TabButtons v-model="state" :options="stateOptions" />
					<TextInput
						v-model="text"
						class="w-full sm:w-56"
						type="text"
						:placeholder="__('Title or group...')"
						:aria-label="__('Title or group...')"
					>
						<template #prefix>
							<span class="lucide-search size-4 text-ink-gray-4" aria-hidden="true" />
						</template>
					</TextInput>
				</div>

				<div class="overflow-hidden rounded-6 border border-outline-gray-2">
					<div class="flex items-center justify-between gap-3 bg-surface-gray-2 px-3 py-2">
						<Checkbox
							size="sm"
							:label="__('Select all')"
							:model-value="allTicked"
							:indeterminate="someTicked && !allTicked"
							:disabled="!shown.length"
							@update:model-value="tickAll"
						/>
						<span class="text-sm text-ink-gray-5" role="status">
							{{ __('{0} of {1} selected', [ticked.size, rows.length]) }}
						</span>
					</div>
					<ul class="max-h-80 divide-y divide-outline-gray-1 overflow-y-auto">
						<li v-for="row in shown" :key="row.key" data-testid="publish-row">
							<label class="flex cursor-pointer items-center gap-2.5 px-3 py-2 hover:bg-surface-gray-1">
								<Checkbox
									size="sm"
									:model-value="ticked.has(row.key)"
									:aria-label="row.title"
									@update:model-value="tick(row.key, $event)"
								/>
								<span
									class="size-4 shrink-0 text-ink-gray-5"
									:class="row.isExternalLink ? 'lucide-link' : 'lucide-file-text'"
									aria-hidden="true"
								/>
								<span class="min-w-0 flex-1">
									<span class="block truncate text-sm text-ink-gray-8">{{ row.title }}</span>
									<span v-if="row.trail.length" class="block truncate text-xs text-ink-gray-5">
										{{ row.trail.join(' / ') }}
									</span>
								</span>
								<Badge size="sm" :theme="row.isPublished ? 'green' : 'gray'">
									{{ row.isPublished ? __('Published') : __('Unpublished') }}
								</Badge>
							</label>
						</li>
						<li v-if="!shown.length" class="px-3 py-8 text-center text-sm text-ink-gray-5">
							{{ __('No pages found') }}
						</li>
					</ul>
				</div>

				<p class="text-p-sm text-ink-gray-5">
					{{ __('The change joins your change request. Readers see it once the request is merged.') }}
				</p>
			</div>
		</template>
		<template #actions>
			<div class="flex flex-wrap justify-end gap-2">
				<Button
					variant="outline"
					:disabled="!toUnpublish.length || saving"
					:label="__('Unpublish ({0})', [toUnpublish.length])"
					@click="save(false)"
				/>
				<Button
					variant="solid"
					:disabled="!toPublish.length"
					:loading="saving"
					:label="__('Publish ({0})', [toPublish.length])"
					@click="save(true)"
				/>
			</div>
		</template>
	</Dialog>
</template>

<script setup>
import { useStartEditing } from '@/composables/useStartEditing';
import { filterRows, keysToChange, publishableRows } from '@/lib/publishPages';
import { useDraftWorkspaceStore } from '@/stores/draftWorkspace';
import { useSpaceStore } from '@/stores/space';
import {
	Badge,
	Button,
	Checkbox,
	Dialog,
	TabButtons,
	TextInput,
	toast,
} from 'frappe-ui';
import { computed, ref, watch } from 'vue';

const props = defineProps({
	tree: { type: Object, required: true },
	// The group it was opened from; without it, the whole space.
	parentKey: { type: String, default: null },
});
const open = defineModel('open', { type: Boolean, default: false });

const draftStore = useDraftWorkspaceStore();
const spaceStore = useSpaceStore();
const { requireEditing } = useStartEditing();

const state = ref('all');
const text = ref('');
const ticked = ref(new Set());
const saving = ref(false);

const stateOptions = [
	{ label: __('All'), value: 'all' },
	{ label: __('Published'), value: 'published' },
	{ label: __('Unpublished'), value: 'unpublished' },
];

watch(open, (isOpen) => {
	if (!isOpen) return;
	state.value = 'all';
	text.value = '';
	ticked.value = new Set();
});

const rows = computed(() =>
	open.value ? publishableRows(props.tree, props.parentKey) : [],
);
const shown = computed(() =>
	filterRows(rows.value, { state: state.value, text: text.value }),
);
const toPublish = computed(() => keysToChange(rows.value, ticked.value, true));
const toUnpublish = computed(() =>
	keysToChange(rows.value, ticked.value, false),
);

const allTicked = computed(
	() =>
		shown.value.length > 0 &&
		shown.value.every((row) => ticked.value.has(row.key)),
);
const someTicked = computed(() =>
	shown.value.some((row) => ticked.value.has(row.key)),
);

function tick(key, isTicked) {
	const next = new Set(ticked.value);
	if (isTicked) next.add(key);
	else next.delete(key);
	ticked.value = next;
}

// Only the pages on screen: what a filter hides is neither ticked nor unticked.
function tickAll(isTicked) {
	const next = new Set(ticked.value);
	for (const row of shown.value) {
		if (isTicked) next.add(row.key);
		else next.delete(row.key);
	}
	ticked.value = next;
}

async function save(publish) {
	const keys = publish ? toPublish.value : toUnpublish.value;
	saving.value = true;
	try {
		const started = await requireEditing(
			publish
				? __('Publish pages in {0}', [spaceStore.doc?.space_name])
				: __('Unpublish pages in {0}', [spaceStore.doc?.space_name]),
		);
		if (!started) return;
		const results = await Promise.allSettled(
			keys.map((key) =>
				draftStore.updateNode(key, { is_published: publish ? 1 : 0 }),
			),
		);
		const refused = results.find((result) => result.status === 'rejected');
		if (refused) {
			toast.error(
				refused.reason?.messages?.[0] || __('Error updating publish status'),
			);
			return;
		}
		toast.success(
			publish
				? __('{0} pages will be published', [keys.length])
				: __('{0} pages will be unpublished', [keys.length]),
		);
		open.value = false;
	} finally {
		saving.value = false;
	}
}
</script>
