<script setup lang="ts">
import { PlayIcon, PlusIcon } from '@lumen/assets'
import { ContextMenu, defineMessages, injectNotificationManager, useVIntl } from '@lumen/ui'
import dayjs from 'dayjs'
import { computed, inject, onActivated, ref } from 'vue'

import FeaturedPackCard from '@/components/ui/FeaturedPackCard.vue'
import HomeHeroBand from '@/components/ui/home/HomeHeroBand.vue'
import HomeRecents from '@/components/ui/home/HomeRecents.vue'
import HomeServers from '@/components/ui/home/HomeServers.vue'
import LibrarySection from '@/components/ui/library/index.vue'
import WelcomeScreen from '@/components/ui/WelcomeScreen.vue'
import { useAppEvent } from '@/composables/use-app-event'
import { toError } from '@/helpers/errors'
import { list } from '@/helpers/instance'
import type { GameInstance } from '@/helpers/types'
import { useRootBreadcrumb } from '@/providers/breadcrumbs'
import { injectOnboardingChecklist } from '@/providers/onboarding-checklist'

defineOptions({
	name: 'LibraryPage',
})

const { handleError } = injectNotificationManager()
const { formatMessage } = useVIntl()
const { hasCreatedInstance, isReady } = injectOnboardingChecklist()
const showCreationModal = inject<() => void>('showCreationModal')
const pageOptions = ref<InstanceType<typeof ContextMenu>>()

const messages = defineMessages({
	home: {
		id: 'app.navigation.home',
		defaultMessage: 'Home',
	},
	newInstance: {
		id: 'app.library.context-menu.create-instance',
		defaultMessage: 'New instance',
	},
	libraryActionsLabel: {
		id: 'app.library.actions.label',
		defaultMessage: 'Library actions',
	},
})

const homeBreadcrumb = useRootBreadcrumb({
	slot: 'root',
	id: 'home',
	label: formatMessage(messages.home),
	to: '/',
	visual: { type: 'icon', component: PlayIcon },
})
onActivated(homeBreadcrumb.reset)

const instances = ref<GameInstance[]>([])
let latestInstanceFetch = 0

const continueInstance = computed(() => {
	if (instances.value.length === 0) return null
	return instances.value
		.slice()
		.sort((a, b) => dayjs(b.last_played ?? b.created).diff(dayjs(a.last_played ?? a.created)))[0]
})

const recentInstances = computed(() =>
	instances.value
		.filter((instance) => instance.id !== continueInstance.value?.id && instance.last_played)
		.sort((a, b) => dayjs(b.last_played).diff(dayjs(a.last_played)))
		.slice(0, 3),
)

const hasFeaturedPack = computed(() =>
	instances.value.some((instance) => instance.name.toLowerCase() === 'lumen pack 26.2'),
)

async function fetchInstances() {
	const fetchId = ++latestInstanceFetch
	try {
		const nextInstances = await list()
		if (fetchId === latestInstanceFetch) {
			instances.value = nextInstances
		}
	} catch (error: unknown) {
		if (fetchId === latestInstanceFetch) {
			handleError(toError(error))
		}
	}
}

if (hasCreatedInstance.value) {
	await fetchInstances()
}

useAppEvent('instance', fetchInstances)
useAppEvent('instance_groups_changed', fetchInstances)

function openPageContextMenu(event: MouseEvent) {
	if (
		!(event.target instanceof HTMLElement) ||
		!event.target.hasAttribute('data-library-page-background')
	) {
		return
	}

	event.preventDefault()
	event.stopPropagation()
	pageOptions.value?.open(event, [
		{
			id: 'new_instance',
			label: formatMessage(messages.newInstance),
			icon: PlusIcon,
			action: () => showCreationModal?.(),
		},
	])
}
</script>

<template>
	<WelcomeScreen v-if="isReady && !hasCreatedInstance" />
	<div
		v-else-if="isReady"
		data-library-page-background
		class="home-stage flex flex-col gap-5 p-6"
		@contextmenu="openPageContextMenu"
	>
		<HomeHeroBand :instance="continueInstance" />
		<HomeRecents :instances="recentInstances" />
		<HomeServers :instances="instances" />
		<section class="home-stage__library">
			<LibrarySection :instances="instances">
				<template #promo>
					<FeaturedPackCard :installed="hasFeaturedPack" @installed="fetchInstances" />
				</template>
			</LibrarySection>
		</section>
		<ContextMenu ref="pageOptions" :label="formatMessage(messages.libraryActionsLabel)" />
	</div>
</template>

<style scoped lang="scss">
.home-stage {
	background: transparent;
}

.home-stage__library {
	padding-top: 0.5rem;
}
</style>
