<!-- //// Neoffice — added file (no upstream equivalent). Wiki flavour of the
     shared Neoffice chrome; falls back to upstream's own library sidebar
     (LibrarySidebar, the top level of the 3.3.0 drill-in navigation; it was
     Sidebar.vue until then) when the cockpit cannot boot, so the app never
     loses its navigation. ADR-015. -->
<template>
	<LibrarySidebar v-if="failed" />
	<NeoCockpitBridge
		v-else
		:surface-app="surfaceApp"
		:context-nav="contextNav"
		:navigate="navigate"
		@failed="failed = true"
	/>
</template>

<script setup>
/**
 * Wiki flavor of the shared Neoffice chrome (NeoCockpit). Maps the nav items
 * (Overview, Spaces, Change Requests, Settings) into contextNav; the native
 * library sidebar is kept as auto fallback (and for guests, where the cockpit
 * boot endpoint denies access anyway). Recipe: neoffice ADR-015.
 */
import LibrarySidebar from '@/components/LibrarySidebar.vue';
import NeoCockpitBridge from '@/components/NeoCockpitBridge.vue';

import { useCommandPalette } from '@/composables/useCommandPalette';
import { useNewSpaceRequest } from '@/composables/useNewSpaceRequest';
import { orderSpaces, usePinnedSpaces } from '@/composables/usePinnedSpaces';
import { useWikiSettings } from '@/composables/useWikiSettings';
import { useUserStore } from '@/stores/user';
import { createResource } from 'frappe-ui';
import { computed, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';

const router = useRouter();
const route = useRoute();
const failed = ref(false);
const userStore = useUserStore();
const { open: openWikiSettings } = useWikiSettings();
const { open: openCommandPalette } = useCommandPalette();
const { requestNewSpace } = useNewSpaceRequest();

const surfaceApp = {
	name: 'wiki',
	title: 'Wiki',
	logo: '/assets/wiki/images/wiki-logo.png',
};

function navigate(r) {
	if (!r) return;
	if (r.startsWith('/app') || r.startsWith('http')) window.location.href = r;
	else router.push(r);
}

// Upstream's own sidebar, which this menu replaces, held three things nobody could reach any more once it was gone: the
// search, « New Space » and the pinned spaces. Whatever upstream adds to LibrarySidebar.vue has to be offered here too.
// contract `menu-search-new-space-pins` of NEOFFICE_FORK_MARKERS.md.
const { pinnedSpaces } = usePinnedSpaces();
const pinnedResource = createResource({ url: 'frappe.client.get_list' });
watch(
	pinnedSpaces,
	(names) => {
		if (!names.length) return;
		pinnedResource.submit({
			doctype: 'Wiki Space',
			fields: ['name', 'space_name'],
			filters: { name: ['in', names] },
			limit_page_length: names.length,
		});
	},
	{ immediate: true, deep: true },
);
const pinnedItems = computed(() =>
	orderSpaces(pinnedResource.data || [], pinnedSpaces.value)
		.filter((space) => pinnedSpaces.value.includes(space.name))
		.map((space) => ({
			label: space.space_name || space.name,
			icon: 'lucide-book-open',
			active: route.params.spaceId === space.name,
			onClick: () =>
				router.push({ name: 'SpaceDetails', params: { spaceId: space.name } }),
		})),
);

async function createSpace() {
	await router.push({ name: 'AllSpaces' });
	requestNewSpace();
}

const contextNav = computed(() => {
	const items = [
		{
			label: __('Search the wiki'),
			icon: 'lucide-search',
			onClick: () => openCommandPalette('click'),
		},
	];
	// The Overview (page-view analytics, 3.3.0) is the managers' landing page. Named for what it holds: in French
	// « Overview » and « Preview » are the same word, « Aperçu », and the Preview button of a draft is on the same screen.
	if (userStore.isWikiManager) {
		items.push({
			label: __('Analytics'),
			icon: 'lucide-layout-grid',
			to: { name: 'Overview' },
		});
	}
	// "SpaceList" was renamed "AllSpaces" in 3.3.0.
	items.push({
		label: __('Spaces'),
		icon: 'lucide-rocket',
		to: { name: 'AllSpaces' },
	});
	if (userStore.data?.is_logged_in) {
		items.push({
			label: __('Change Requests'),
			icon: 'lucide-git-branch',
			to: { name: 'ChangeRequests' },
		});
	}
	if (userStore.isWikiManager) {
		items.push({
			label: __('New Space'),
			icon: 'lucide-plus',
			onClick: createSpace,
		});
	}
	// The app's own sidebar held « Settings » for a manager; it is replaced here, so the cockpit offers it
	// (maintenance#1096: on a desktop a manager had no way left to open the dialog).
	if (userStore.isWikiManager) {
		items.push({
			label: __('Settings'),
			icon: 'lucide-settings',
			onClick: () => openWikiSettings(),
		});
	}
	return [
		{
			items: items.map((item) => ({
				label: item.label,
				icon: item.icon,
				// The Overview lives at "/", which every path starts with: match it by name.
				active: item.to
					? item.to.name === 'Overview'
						? route.name === 'Overview'
						: route.path.startsWith(router.resolve(item.to).path)
					: false,
				onClick: item.onClick || (() => router.push(item.to)),
			})),
		},
		...(pinnedItems.value.length
			? [{ label: __('Pinned spaces'), items: pinnedItems.value }]
			: []),
	];
});
</script>
