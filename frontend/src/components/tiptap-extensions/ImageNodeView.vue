<template>
    <NodeViewWrapper class="wiki-image-wrapper my-2">
        <!-- //// Neoffice — `relative` added: the size bar at the foot of this block hangs under the image. -->
        <div
            class="relative max-w-full"
            :class="alignClass"
            :style="{ width: frameWidth ? `${frameWidth}px` : 'fit-content' }"
        >
            <div
                class="relative isolate overflow-hidden rounded-4"
                :class="{ 'ring-2 ring-outline-gray-3 ring-offset-2 ring-offset-[var(--surface-base)]': selected }"
            >
                <img
                    ref="imageRef"
                    :src="displayedSrc"
                    :alt="node.attrs.alt || ''"
                    :title="node.attrs.title || ''"
                    class="wiki-image block rounded-4"
                    :class="[frameWidth ? 'w-full' : 'max-w-full', { 'brightness-75': isUploading }]"
                    @click="selectNode"
                />
                <div
                    v-if="isEditable && hasFile && (selected || menuOpen)"
                    class="absolute end-2.5 top-2.5 z-20"
                >
                    <Dropdown v-model:open="menuOpen" :options="menuOptions" align="end">
                        <template #trigger>
                            <!-- //// Neoffice — i18n: the labels of the image menu and its controls are wrapped in __() here and in the
                                 script below; upstream (3.4.0) writes them in English, so an author working in French saw them in English. -->
                            <button
                                type="button"
                                :class="CHROME_BUTTON"
                                :aria-label="__('Image options')"
                                @click.stop
                                @pointerdown.stop
                            >
                                <span class="lucide-ellipsis size-4" aria-hidden="true" />
                            </button>
                        </template>
                    </Dropdown>
                </div>
                <!-- //// Neoffice — i18n, see the note on the menu button above. -->
                <button
                    v-if="isEditable && hasFile && selected"
                    type="button"
                    :class="[CHROME_BUTTON, 'absolute bottom-2.5 right-2.5 z-30 cursor-nwse-resize touch-none']"
                    :aria-label="__('Resize image')"
                    @pointerdown.prevent.stop="startResize"
                    @keydown="resizeWithKeys"
                >
                    <span class="lucide-move-diagonal-2 size-4" aria-hidden="true" />
                </button>
                <input
                    v-if="canReplace"
                    ref="fileInput"
                    type="file"
                    accept="image/*"
                    class="hidden"
                    @change="uploadSelectedFile"
                />
                <div
                    v-if="isUploading"
                    class="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-black/35 text-sm text-white"
                >
                    <LoadingIndicator class="size-5" />
                    <!-- //// Neoffice — i18n, see the note on the menu button above. -->
                    <span>{{ __('Uploading…') }}</span>
                </div>
            </div>
            <!-- //// Neoffice — i18n, see the note on the menu button above. -->
            <div v-if="node.attrs.error" class="wiki-image-error py-2 text-center text-sm text-ink-red-4">
                {{ __('Upload failed: {0}', [node.attrs.error]) }}
            </div>
            <!-- //// Neoffice — i18n, see the note on the menu button above. -->
            <input
                v-else-if="isEditable && showCaption"
                ref="captionInput"
                v-model="caption"
                type="text"
                draggable="false"
                class="h-7 w-full border-none bg-transparent text-center text-sm italic text-ink-gray-6 placeholder-ink-gray-4 focus:ring-0"
                :placeholder="__('Add a caption')"
                :aria-label="__('Caption')"
                @input="updateCaption"
                @keydown="handleKeydown"
            />
            <div
                v-else-if="!isEditable && node.attrs.caption"
                class="px-1 pt-1 text-center text-sm italic text-ink-gray-6"
            >
                {{ node.attrs.caption }}
            </div>
            <!-- //// Neoffice — added block: one click for a usual width, or a width typed in pixels, so that the captures of a
                 page all have the same one. Our editor had it (e5c5ae93); 3.4.0 only leaves a corner to drag, which never
                 gives the same width twice. contract `image-size-buttons` of NEOFFICE_FORK_MARKERS.md. -->
            <div
                v-if="isEditable && hasFile && selected && !dragWidth"
                class="absolute top-full z-30 mt-1.5 flex w-max items-center gap-0.5 rounded-6 border border-outline-gray-2 bg-surface-elevation-2 p-1 shadow-lg"
                :class="sizeBarClass"
                role="group"
                :aria-label="__('Image width')"
                data-testid="image-size-bar"
            >
                <button
                    v-for="option in sizeOptions"
                    :key="option.label"
                    type="button"
                    class="h-7 min-w-7 rounded-4 px-1.5 text-sm text-ink-gray-7 hover:bg-surface-gray-2"
                    :class="{ 'bg-surface-gray-3 text-ink-gray-9': option.value === currentSize }"
                    :aria-pressed="option.value === currentSize"
                    :title="option.title"
                    @click.stop="props.updateAttributes(sizedWidth(option.value))"
                >
                    {{ option.label }}
                </button>
                <span class="mx-1 h-4 border-s border-outline-gray-2" aria-hidden="true" />
                <input
                    type="number"
                    class="h-7 w-16 rounded-4 border border-outline-gray-2 bg-surface-base px-1.5 text-end text-sm text-ink-gray-8 focus:ring-0"
                    :value="node.attrs.width || ''"
                    :min="MIN_TYPED_WIDTH"
                    :max="MAX_TYPED_WIDTH"
                    :placeholder="__('px')"
                    :aria-label="__('Width in pixels')"
                    @change="setTypedWidth"
                    @keydown.enter.prevent="$event.target.blur()"
                    @click.stop
                />
            </div>
        </div>
    </NodeViewWrapper>
</template>

<script setup>
import { useNodeViewEditable } from '@/composables/useNodeViewEditable';
import { useTheme } from '@/composables/useTheme';
import { NodeViewWrapper } from '@tiptap/vue-3';
import { Dropdown, LoadingIndicator } from 'frappe-ui';
import { computed, nextTick, onBeforeUnmount, ref, toRaw, watch } from 'vue';
//// Neoffice — withoutImageSizeClass: a width chosen here replaces a size class of the image (#1085).
import { withoutImageSizeClass } from './image-markdown.js';

const CHROME_BUTTON =
	'flex size-7 items-center justify-center rounded-4 bg-black-overlay-300 text-white transition-colors hover:bg-black-overlay-400 active:bg-black-overlay-500 data-[state=open]:bg-black-overlay-500';
const MIN_WIDTH = 50;
//// Neoffice — added: the bounds of the width typed in the size bar.
const MIN_TYPED_WIDTH = 100;
const MAX_TYPED_WIDTH = 2000;

const props = defineProps({
	node: {
		type: Object,
		required: true,
	},
	updateAttributes: {
		type: Function,
		required: true,
	},
	selected: {
		type: Boolean,
		default: false,
	},
	editor: {
		type: Object,
		required: true,
	},
	getPos: {
		type: Function,
		required: true,
	},
	extension: {
		type: Object,
		required: true,
	},
});

// The reactive proxy fails ProseMirror's "mismatched transaction" check.
const editor = toRaw(props.editor);
const isEditable = useNodeViewEditable(editor);
const { resolvedTheme } = useTheme();
const imageRef = ref(null);
const captionInput = ref(null);
const fileInput = ref(null);
const caption = ref(props.node.attrs.caption || '');
const replacingVariant = ref(null);
const isReplacing = ref(false);
const menuOpen = ref(false);
const dragWidth = ref(null);
// Only images added in this session have an uploadId.
const captionOpen = ref(!!props.node.attrs.uploadId);

const isUploading = computed(
	() => props.node.attrs.loading || isReplacing.value,
);
const hasFile = computed(
	() => !!props.node.attrs.src && !isUploading.value && !props.node.attrs.error,
);
const frameWidth = computed(() => dragWidth.value ?? props.node.attrs.width);
const showCaption = computed(
	() => captionOpen.value || !!props.node.attrs.caption,
);

const alignClass = computed(
	() =>
		({ left: 'mr-auto', right: 'ml-auto' })[props.node.attrs.align] ||
		'mx-auto',
);

const displayedSrc = computed(() =>
	resolvedTheme.value === 'dark' && props.node.attrs.darkSrc
		? props.node.attrs.darkSrc
		: props.node.attrs.src,
);

const canReplace = computed(
	() => isEditable.value && !!props.extension.options.uploadImage,
);

//// Neoffice — i18n: every label of the menu below goes through __() (upstream writes them in English).
const menuOptions = computed(() => [
	{
		group: 'caption',
		hideLabel: true,
		options: [
			{
				label: __('Caption'), //// Neoffice — i18n, see menuOptions
				icon: 'lucide-captions',
				switch: true,
				switchValue: showCaption.value,
				onClick: toggleCaption,
			},
		],
	},
	{
		group: __('Align'), //// Neoffice — i18n, see menuOptions
		options: [
			{ value: 'left', label: __('Left'), icon: 'lucide-align-left' }, //// Neoffice — i18n, see menuOptions
			{ value: 'center', label: __('Center'), icon: 'lucide-align-center' }, //// Neoffice — i18n, see menuOptions
			{ value: 'right', label: __('Right'), icon: 'lucide-align-right' }, //// Neoffice — i18n, see menuOptions
		].map(({ value, label, icon }) => ({
			label,
			icon,
			selected: (props.node.attrs.align || 'center') === value,
			onClick: () =>
				props.updateAttributes({ align: value === 'center' ? null : value }),
		})),
	},
	...(canReplace.value
		? [
				{
					group: 'replace',
					hideLabel: true,
					options: [
						{
							//// Neoffice — i18n, see menuOptions
							label: __('Replace image'),
							icon: 'lucide-refresh-cw',
							submenu: replaceOptions.value,
						},
					],
				},
			]
		: []),
]);

//// Neoffice — i18n, see menuOptions above.
const replaceOptions = computed(() => [
	{
		label: __('For both modes'), //// Neoffice — i18n, see menuOptions
		icon: 'lucide-image',
		onClick: () => chooseFile('both'),
	},
	{
		label: __('For light mode'), //// Neoffice — i18n, see menuOptions
		icon: 'lucide-sun',
		onClick: () => chooseFile('light'),
	},
	{
		label: __('For dark mode'), //// Neoffice — i18n, see menuOptions
		icon: 'lucide-moon',
		onClick: () => chooseFile('dark'),
	},
	...(props.node.attrs.darkSrc
		? [
				{
					label: __('Remove dark mode image'), //// Neoffice — i18n, see menuOptions
					icon: 'lucide-trash-2',
					onClick: () => props.updateAttributes({ darkSrc: null }),
				},
			]
		: []),
]);

function toggleCaption() {
	captionOpen.value = !showCaption.value;
	if (captionOpen.value) {
		nextTick(() => captionInput.value?.focus());
	} else if (props.node.attrs.caption) {
		caption.value = '';
		props.updateAttributes({ caption: null });
	}
}

function chooseFile(variant) {
	replacingVariant.value = variant;
	fileInput.value?.click();
}

async function uploadSelectedFile(event) {
	const file = event.target.files?.[0];
	event.target.value = '';
	if (!file) return;

	isReplacing.value = true;
	let url;
	try {
		url = await props.extension.options.uploadImage(file);
	} catch {
		// uploadImage already told the author; the image keeps its current file.
		return;
	} finally {
		isReplacing.value = false;
	}
	if (editor.isDestroyed) return;

	const attributes = {
		both: { src: url, darkSrc: null },
		light: { src: url },
		dark: { darkSrc: url },
	};
	props.updateAttributes(attributes[replacingVariant.value]);
}

function maxWidth() {
	return editor.view.dom.clientWidth;
}

function clampWidth(width) {
	return Math.round(Math.min(Math.max(width, MIN_WIDTH), maxWidth()));
}

let stopDragTracking = null;

function startResize(event) {
	selectNode();
	const startX = event.clientX;
	const startWidth = imageRef.value.offsetWidth;
	const onMove = (moveEvent) => {
		dragWidth.value = clampWidth(startWidth + moveEvent.clientX - startX);
	};
	window.addEventListener('pointermove', onMove);
	window.addEventListener('pointerup', stopResize);
	document.body.style.cursor = 'nwse-resize';
	stopDragTracking = () => {
		window.removeEventListener('pointermove', onMove);
		window.removeEventListener('pointerup', stopResize);
		document.body.style.cursor = '';
	};
}

function stopResize() {
	stopDragTracking?.();
	if (dragWidth.value && !editor.isDestroyed) {
		//// Neoffice — sizedWidth(): the size class (img-md…) goes with a width chosen here (#1085).
		props.updateAttributes(sizedWidth(dragWidth.value));
	}
	dragWidth.value = null;
}

onBeforeUnmount(() => stopDragTracking?.());

function resizeWithKeys(event) {
	const step = { ArrowLeft: -20, ArrowUp: -20, ArrowRight: 20, ArrowDown: 20 }[
		event.key
	];
	if (!step) return;
	event.preventDefault();
	//// Neoffice — sizedWidth(), as in stopResize (#1085).
	props.updateAttributes(
		sizedWidth(clampWidth(imageRef.value.offsetWidth + step)),
	);
}

//// Neoffice — added. A hand-written <img class="img-md"> keeps its class through a save
//// (image-markdown.js), and the reader's CSS for a size class (img-xs … img-full) wins over a
//// width: once the image is resized here, its size class has to go, or the reader would show
//// the old size. The other classes (img-center, img-shadow…) stay (neoffice-maintenance#1085).
function sizedWidth(width) {
	return {
		width,
		className: withoutImageSizeClass(props.node.attrs.className),
	};
}

//// Neoffice — added, down to the watch below: the size bar (contract `image-size-buttons`). The widths are the ones our
//// editor offered, so pages written with them keep matching a button.
const sizeOptions = [
	{ label: 'S', value: 320 },
	{ label: 'M', value: 480 },
	{ label: 'L', value: 720 },
	{ label: 'XL', value: 960 },
	{ label: '100%', value: null },
].map((option) => ({
	...option,
	title: option.value
		? __('{0} pixels wide', [option.value])
		: __('The whole width of the page'),
}));

// An image sized by a class of its own (img-md…) matches no button.
const currentSize = computed(() => {
	const { width, className } = props.node.attrs;
	const sizedByClass =
		(className || '') !== (withoutImageSizeClass(className) || '');
	return sizedByClass && !width ? undefined : width ? Number(width) : null;
});

const sizeBarClass = computed(
	() =>
		({ left: 'start-0', right: 'end-0' })[props.node.attrs.align] ||
		'left-1/2 -translate-x-1/2',
);

function setTypedWidth(event) {
	const typed = Number.parseInt(event.target.value, 10);
	const width = Number.isNaN(typed)
		? null
		: Math.min(Math.max(typed, MIN_TYPED_WIDTH), MAX_TYPED_WIDTH);
	event.target.value = width ?? '';
	props.updateAttributes(sizedWidth(width));
}

// Watch for external changes to caption attribute
watch(
	() => props.node.attrs.caption,
	(newCaption) => {
		if (newCaption !== caption.value) {
			caption.value = newCaption || '';
		}
	},
);

function updateCaption() {
	// Keeps the field open while the author clears it to retype.
	captionOpen.value = true;
	props.updateAttributes({ caption: caption.value });
}

function selectNode() {
	const pos = props.getPos();
	if (typeof pos === 'number') {
		editor.commands.setNodeSelection(pos);
	}
}

function handleKeydown(event) {
	const pos = props.getPos();
	if (typeof pos !== 'number') return;

	if (event.key === 'Enter') {
		event.preventDefault();
		// Insert paragraph after image and move cursor there
		const endPos = pos + props.node.nodeSize;
		editor
			.chain()
			.focus()
			.insertContentAt(endPos, { type: 'paragraph' })
			.setTextSelection(endPos + 1)
			.run();
	} else if (event.key === 'Escape' || event.key === 'ArrowDown') {
		event.preventDefault();
		// Move cursor after the image
		const endPos = pos + props.node.nodeSize;
		editor.chain().focus().setTextSelection(endPos).run();
	} else if (event.key === 'ArrowUp') {
		event.preventDefault();
		// Move cursor before the image
		editor.chain().focus().setTextSelection(pos).run();
	} else if (event.key === 'Backspace' && !caption.value) {
		event.preventDefault();
		toggleCaption();
		selectNode();
	}
}
</script>

<style scoped>
.wiki-image-wrapper.ProseMirror-selectednode,
.wiki-image-wrapper:focus {
    outline: none;
}

.wiki-image {
    margin: 0;
    height: auto;
    cursor: pointer;
}
</style>
