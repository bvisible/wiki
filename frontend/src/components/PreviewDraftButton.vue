<!-- //// Neoffice — added file (no upstream equivalent): while a page is being edited, open it as a client will see it once
     //// the change request is merged. Upstream had such a preview for one day and removed it (a527a363). -->
<template>
	<Button
		v-if="visible"
		variant="outline"
		:loading="opening"
		:disabled="Boolean(blockedReason)"
		:title="blockedReason || __('See this page as a reader will')"
		:aria-label="__('Preview')"
		@click="open"
	>
		<template #prefix>
			<span class="lucide-eye size-4" aria-hidden="true" />
		</template>
		<span class="neo-page-head-label max-sm:hidden">{{ __('Preview') }}</span>
	</Button>
</template>

<script setup>
import { Button } from 'frappe-ui';
import { computed, ref } from 'vue';
import { useChangeRequestActions } from '../composables/useChangeRequestActions';
import { useChangeRequestStore } from '../stores/changeRequest';
import { useDraftWorkspaceStore } from '../stores/draftWorkspace';
import { useSpaceStore } from '../stores/space';

const props = defineProps({
	docKey: { type: String, default: undefined },
});

const crStore = useChangeRequestStore();
const draftStore = useDraftWorkspaceStore();
const spaceStore = useSpaceStore();
const crActions = useChangeRequestActions();
const opening = ref(false);

const visible = computed(
	() =>
		spaceStore.isEditing &&
		crStore.hasActiveChangeRequest &&
		(crStore.changeCount > 0 || draftStore.hasUnsavedEditorContent),
);

// An unsaved buffer is not a blocker: the action saves it first.
const blockedReason = computed(() =>
	['pending', 'uploading'].includes(draftStore.finalizationBlocker)
		? __('Saving your changes...')
		: '',
);

async function open() {
	opening.value = true;
	try {
		await crActions.previewDraft(props.docKey);
	} finally {
		opening.value = false;
	}
}
</script>
