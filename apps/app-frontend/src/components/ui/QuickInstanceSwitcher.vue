<script setup>
import {
	ClockIcon,
	EyeIcon,
	FolderOpenIcon,
	PlayIcon,
	SpinnerIcon,
	StopCircleIcon,
} from '@lumen/assets'
import {
	Avatar,
	commonMessages,
	ContextMenu,
	defineMessages,
	injectNotificationManager,
	useVIntl,
} from '@lumen/ui'
import { useQueryClient } from '@tanstack/vue-query'
import dayjs from 'dayjs'
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import NavButton from '@/components/ui/NavButton.vue'
import { useAppEvent } from '@/composables/use-app-event'
import { handleSevereError } from '@/composables/use-error.js'
import { trackEvent } from '@/helpers/analytics'
import { getInstanceIconUrl, kill, list, run } from '@/helpers/instance'
import { get_all } from '@/helpers/process'
import { showInstanceInFolder } from '@/helpers/utils'
import { instanceKeys } from '@/pages/instance/query-options'

const props = defineProps({
	expanded: {
		type: Boolean,
		default: false,
	},
	dock: {
		type: Boolean,
		default: false,
	},
})

const ITEM_SIZE = 52
const APPROX_USED_VERTICAL_SPACE = 320
const APPROX_USED_VERTICAL_SPACE_DOCK = 260
const STORAGE_KEY = 'Lumen-quick-instance-count'

const { handleError } = injectNotificationManager()
const queryClient = useQueryClient()
const router = useRouter()
const instanceOptions = ref()
const runningInstances = ref([])

const { formatMessage } = useVIntl()
const railMessages = defineMessages({
	playtimeTotal: { id: 'app.nav.playtime-total', defaultMessage: '{time} total' },
	playtimeUnderMinute: { id: 'app.nav.playtime-under-minute', defaultMessage: 'under a minute' },
	playtimeMinutes: { id: 'app.nav.playtime-minutes', defaultMessage: '{m} min' },
	playtimeHours: { id: 'app.nav.playtime-hours', defaultMessage: '{h} hr' },
	playtimeHoursMinutes: { id: 'app.nav.playtime-hours-minutes', defaultMessage: '{h} hr {m} min' },
	quickSwitch: { id: 'app.nav.quick-switch', defaultMessage: 'Library' },
	emptyLibrary: {
		id: 'app.nav.library-empty',
		defaultMessage: 'No instances yet',
	},
})

const totalPlaySeconds = computed(() =>
	allInstances.value.reduce(
		(sum, instance) =>
			sum + (instance.submitted_time_played ?? 0) + (instance.recent_time_played ?? 0),
		0,
	),
)

function formatPlayTime(secs) {
	if (!secs || secs < 60) {
		return formatMessage(railMessages.playtimeUnderMinute)
	}
	const h = Math.floor(secs / 3600)
	const m = Math.floor((secs % 3600) / 60)
	if (h <= 0) {
		return formatMessage(railMessages.playtimeMinutes, { m })
	}
	if (m <= 0) {
		return formatMessage(railMessages.playtimeHours, { h })
	}
	return formatMessage(railMessages.playtimeHoursMinutes, { h, m })
}

const maxAuto = ref(0)
const allInstances = ref([])
const dragging = ref(false)

const stored = localStorage.getItem(STORAGE_KEY)
const userLimit = ref(stored === null ? null : Number(stored))

const maxVisible = computed(() => Math.min(maxAuto.value, allInstances.value.length))
const visibleCount = computed(() => Math.min(userLimit.value ?? maxVisible.value, maxVisible.value))
const recentInstances = computed(() => allInstances.value.slice(0, visibleCount.value))
const canDrag = computed(() => maxVisible.value > 0)
const showOverdrag = ref(false)

const updateMaxAuto = () => {
	const reserved = props.dock ? APPROX_USED_VERTICAL_SPACE_DOCK : APPROX_USED_VERTICAL_SPACE
	maxAuto.value = Math.max(0, Math.floor((window.innerHeight - reserved) / ITEM_SIZE))
}

const setLimit = (count) => {
	const clamped = Math.max(0, Math.min(count, maxVisible.value))
	if (clamped >= maxVisible.value) {
		userLimit.value = null
		localStorage.removeItem(STORAGE_KEY)
	} else {
		userLimit.value = clamped
		localStorage.setItem(STORAGE_KEY, String(clamped))
	}
}

let dragStartY = 0
let dragStartCount = 0
let wasOverdragging = false
let overdragTimeout = null

const clearOverdragFlash = () => {
	showOverdrag.value = false
	if (overdragTimeout !== null) {
		clearTimeout(overdragTimeout)
		overdragTimeout = null
	}
}

const flashOverdrag = () => {
	showOverdrag.value = true
	if (overdragTimeout !== null) {
		clearTimeout(overdragTimeout)
	}
	overdragTimeout = setTimeout(() => {
		showOverdrag.value = false
		overdragTimeout = null
	}, 500)
}

const onDividerPointerDown = (event) => {
	if (!canDrag.value) {
		return
	}
	event.preventDefault()
	dragging.value = true
	wasOverdragging = false
	clearOverdragFlash()
	dragStartY = event.clientY
	dragStartCount = visibleCount.value
	document.body.classList.add('quick-instance-dragging')
	event.currentTarget.setPointerCapture(event.pointerId)
}

const onDividerPointerMove = (event) => {
	if (!dragging.value) {
		return
	}
	const delta = event.clientY - dragStartY
	const target = dragStartCount + Math.round(delta / ITEM_SIZE)
	const isOverdragging = target < 0 || target > maxAuto.value
	if (isOverdragging && !wasOverdragging) {
		flashOverdrag()
	}
	wasOverdragging = isOverdragging
	setLimit(target)
}

const endDrag = (event) => {
	if (!dragging.value) {
		return
	}
	dragging.value = false
	wasOverdragging = false
	clearOverdragFlash()
	document.body.classList.remove('quick-instance-dragging')
	if (event?.currentTarget?.hasPointerCapture?.(event.pointerId)) {
		event.currentTarget.releasePointerCapture(event.pointerId)
	}
}

const onDividerPointerUp = (event) => {
	endDrag(event)
}

const getInstances = async () => {
	const instances = await list().catch(handleError)

	for (const instance of instances) {
		queryClient.setQueryData(instanceKeys.detail(instance.id), instance)
	}

	allInstances.value = instances.sort((a, b) => {
		const dateACreated = dayjs(a.created)
		const dateAPlayed = a.last_played ? dayjs(a.last_played) : dayjs(0)

		const dateBCreated = dayjs(b.created)
		const dateBPlayed = b.last_played ? dayjs(b.last_played) : dayjs(0)

		const dateA = dateACreated.isAfter(dateAPlayed) ? dateACreated : dateAPlayed
		const dateB = dateBCreated.isAfter(dateBPlayed) ? dateBCreated : dateBPlayed

		if (dateA.isSame(dateB)) {
			return a.name.localeCompare(b.name)
		}

		return dateB - dateA
	})
}

await getInstances()
updateMaxAuto()

useAppEvent('instance', async (event) => {
	if (event.event !== 'synced') {
		await getInstances()
	}
})

useAppEvent('process', checkProcesses)

onMounted(() => {
	window.addEventListener('resize', updateMaxAuto)
	checkProcesses()
})

watch(
	() => props.dock,
	() => {
		updateMaxAuto()
	},
)

onUnmounted(() => {
	window.removeEventListener('resize', updateMaxAuto)
	document.body.classList.remove('quick-instance-dragging')
	clearOverdragFlash()
})

const messages = defineMessages({
	dragTooltip: {
		id: 'app.quick-instance-switcher.drag-tooltip',
		defaultMessage: 'Drag to resize',
	},
	dragShowTooltip: {
		id: 'app.quick-instance-switcher.drag-show-tooltip',
		defaultMessage: 'Drag to show recent instances',
	},
	viewInstance: {
		id: 'app.quick-instance-switcher.view-instance',
		defaultMessage: 'View instance',
	},
	instanceActions: {
		id: 'app.quick-instance-switcher.actions.label',
		defaultMessage: 'Instance actions',
	},
	instanceLocked: {
		id: 'app.quick-instance-switcher.instance-locked',
		defaultMessage: 'This instance has been locked',
	},
})

const dividerTooltip = computed(() => {
	if (!canDrag.value || dragging.value) {
		return null
	}
	return formatMessage(visibleCount.value === 0 ? messages.dragShowTooltip : messages.dragTooltip)
})

async function checkProcesses() {
	const processes = (await get_all().catch(handleError)) ?? []
	runningInstances.value = processes.map((process) => process.instance_id)
}

function loaderLabel(instance) {
	const loader = instance.loader === 'vanilla' ? 'Vanilla' : `${instance.loader[0].toUpperCase()}${instance.loader.slice(1)}`
	return `${loader} ${instance.game_version}`
}

async function playInstance(instance) {
	if (instance.quarantined || instance.install_stage !== 'installed') return
	await run(instance.id)
		.catch((err) => handleSevereError(err, { instanceId: instance.id }))
		.finally(() => {
			trackEvent('InstanceStart', {
				loader: instance.loader,
				game_version: instance.game_version,
				source: 'QuickInstanceSwitcher',
			})
		})
}

async function stopInstance(instance) {
	await kill(instance.id).catch(handleError)
	trackEvent('InstanceStop', {
		loader: instance.loader,
		game_version: instance.game_version,
		source: 'QuickInstanceSwitcher',
	})
}

function openContextMenu(event, instance) {
	const playing = runningInstances.value.includes(instance.id)
	instanceOptions.value?.open(event, [
		playing
			? {
					id: 'stop',
					label: formatMessage(commonMessages.stopButton),
					icon: StopCircleIcon,
					tone: 'red',
					action: () => stopInstance(instance),
				}
			: {
					id: 'play',
					label: formatMessage(commonMessages.playButton),
					icon: PlayIcon,
					tone: 'brand',
					disabled: instance.quarantined || instance.install_stage !== 'installed',
					tooltip: instance.quarantined ? formatMessage(messages.instanceLocked) : undefined,
					action: () => playInstance(instance),
				},
		{ type: 'divider' },
		{
			id: 'open-instance',
			label: formatMessage(messages.viewInstance),
			icon: EyeIcon,
			action: () => router.push(`/instance/${encodeURIComponent(instance.id)}`),
		},
		{
			id: 'open-folder',
			label: formatMessage(commonMessages.openFolderButton),
			icon: FolderOpenIcon,
			action: () => showInstanceInFolder(instance.id),
		},
	])
}
</script>

<template>
	<div
		class="flex min-h-0 w-full flex-1 flex-col"
		:class="props.expanded ? 'overflow-hidden' : 'items-center'"
	>
		<p
			v-if="props.expanded && totalPlaySeconds > 0"
			class="mb-2 flex shrink-0 items-center gap-1 px-1 text-[10px] leading-4 text-secondary"
		>
			<ClockIcon class="size-3 shrink-0 opacity-70" aria-hidden="true" />
			<span>{{
				formatMessage(railMessages.playtimeTotal, { time: formatPlayTime(totalPlaySeconds) })
			}}</span>
		</p>

		<Transition name="top-divider">
			<div
				v-if="!props.expanded && recentInstances.length > 0"
				class="top-divider flex items-center justify-center overflow-hidden"
			>
				<div class="h-px w-8 bg-surface-5 shrink-0"></div>
			</div>
		</Transition>
		<TransitionGroup
			name="quick-instance"
			tag="div"
			class="flex min-h-0 flex-col"
			:class="props.expanded ? 'w-full overflow-y-auto' : 'items-center'"
		>
			<div
				v-for="instance in recentInstances"
				:key="instance.id"
				v-tooltip.right="props.expanded ? undefined : instance.name"
				class="quick-instance-item"
				:class="{ 'w-full': props.expanded }"
				@contextmenu.prevent.stop="(event) => openContextMenu(event, instance)"
			>
				<RouterLink
					v-if="props.expanded"
					:to="`/instance/${encodeURIComponent(instance.id)}`"
					class="malvo-tile group"
					active-class="malvo-tile--active"
				>
					<span class="relative flex shrink-0">
						<Avatar
							:src="getInstanceIconUrl(instance.icon_path)"
							size="36px"
							:tint-by="instance.id"
							:class="instance.install_stage !== 'installed' ? 'brightness-[0.25]' : ''"
							pad-transparent-corners
						/>
						<span
							v-if="instance.install_stage !== 'installed'"
							class="absolute inset-0 flex items-center justify-center pointer-events-none"
						>
							<SpinnerIcon class="animate-spin size-4" />
						</span>
					</span>
					<span class="flex min-w-0 flex-1 flex-col gap-0.5">
						<span class="malvo-tile__name truncate">{{ instance.name }}</span>
						<span class="malvo-tile__sub truncate">
							<span v-if="runningInstances.includes(instance.id)" class="malvo-tile__live" />
							{{ runningInstances.includes(instance.id) ? 'W grze' : loaderLabel(instance) }}
						</span>
					</span>
					<button
						type="button"
						class="malvo-tile__action"
						:class="{ 'malvo-tile__action--live': runningInstances.includes(instance.id) }"
						:aria-label="
							formatMessage(
								runningInstances.includes(instance.id)
									? commonMessages.stopButton
									: commonMessages.playButton,
							)
						"
						:disabled="instance.quarantined || instance.install_stage !== 'installed'"
						@click.prevent.stop="
							runningInstances.includes(instance.id) ? stopInstance(instance) : playInstance(instance)
						"
					>
						<StopCircleIcon v-if="runningInstances.includes(instance.id)" class="size-4" />
						<PlayIcon v-else class="size-4" />
					</button>
				</RouterLink>
				<NavButton
					v-else
					:to="`/instance/${encodeURIComponent(instance.id)}`"
					class="relative"
					:expanded="props.expanded"
					:label="props.expanded ? instance.name : undefined"
				>
					<Avatar
						:src="getInstanceIconUrl(instance.icon_path)"
						size="28px"
						:tint-by="instance.id"
						:class="`transition-all ${instance.install_stage !== 'installed' ? `brightness-[0.25] scale-[0.85]` : `group-hover:brightness-75`}`"
						pad-transparent-corners
					/>
					<div
						v-if="instance.install_stage !== 'installed'"
						class="absolute inset-0 flex items-center justify-center z-10 pointer-events-none"
						:class="props.expanded ? 'left-3 w-7' : ''"
					>
						<SpinnerIcon class="animate-spin w-4 h-4" />
					</div>
				</NavButton>
			</div>
		</TransitionGroup>
		<p
			v-if="props.expanded && allInstances.length === 0"
			class="m-0 rounded-xl border border-dashed border-surface-5 px-3 py-4 text-center text-[11px] text-secondary"
		>
			{{ formatMessage(railMessages.emptyLibrary) }}
		</p>
		<ContextMenu ref="instanceOptions" :label="formatMessage(messages.instanceActions)" />
		<div
			v-tooltip.right="props.expanded ? undefined : dividerTooltip"
			class="flex items-center justify-center py-2 select-none"
			:class="canDrag ? 'cursor-ns-resize touch-none group' : ''"
			@pointerdown="onDividerPointerDown"
			@pointermove="onDividerPointerMove"
			@pointerup="onDividerPointerUp"
			@pointercancel="onDividerPointerUp"
		>
			<div
				class="h-px transition-colors duration-200"
				:class="[
					props.expanded ? 'w-full' : 'w-8',
					showOverdrag
						? 'bg-red'
						: canDrag
							? 'bg-surface-5 group-hover:bg-secondary'
							: 'bg-surface-5',
				]"
			></div>
		</div>
	</div>
</template>

<style scoped lang="scss">
.top-divider {
	height: calc(1rem + 1px);
}

.top-divider-enter-active,
.top-divider-leave-active {
	transition:
		opacity 0.25s ease,
		height 0.25s ease;
}

.top-divider-enter-from,
.top-divider-leave-to {
	opacity: 0;
	height: 0;
}

.quick-instance-item {
	height: 3rem;
	overflow: hidden;

	& + & {
		margin-top: 0;
		border-top: 1px solid color-mix(in srgb, var(--surface-5) 70%, transparent);
	}
}

.malvo-tile {
	display: flex;
	align-items: center;
	gap: 0.625rem;
	height: 100%;
	padding: 0 0.5rem;
	border-radius: 0.75rem;
	color: var(--color-text);

	&:hover {
		background: var(--surface-3);
	}

	&--active {
		background: color-mix(in srgb, var(--color-brand) 14%, transparent);
		box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--color-brand) 35%, transparent);
	}

	&__name {
		font-size: 13px;
		font-weight: 600;
		line-height: 1.1;
	}

	&__sub {
		display: flex;
		align-items: center;
		gap: 0.3rem;
		font-size: 11px;
		line-height: 1.1;
		color: var(--color-secondary);
	}

	&__live {
		width: 6px;
		height: 6px;
		border-radius: 9999px;
		background: #7fc4a8;
	}

	&__action {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 1.75rem;
		height: 1.75rem;
		flex-shrink: 0;
		border: 0;
		border-radius: 0.5rem;
		background: var(--emerus-primary);
		color: #fff;
		cursor: pointer;
		opacity: 0;
		transition: opacity 0.15s ease;

		&--live {
			background: var(--surface-5);
			opacity: 1;
		}

		&:disabled {
			cursor: not-allowed;
			background: var(--surface-4);
		}
	}

	&:hover &__action,
	&:focus-within &__action {
		opacity: 1;
	}
}

.quick-instance-enter-active,
.quick-instance-leave-active {
	transition:
		opacity 0.25s ease,
		transform 0.25s ease,
		height 0.25s ease,
		margin-top 0.25s ease;
}

.quick-instance-enter-from,
.quick-instance-leave-to {
	opacity: 0;
	transform: scale(0.5);
	height: 0;
	margin-top: 0 !important;
}

@media (prefers-reduced-motion: reduce) {
	.top-divider-enter-active,
	.top-divider-leave-active,
	.quick-instance-enter-active,
	.quick-instance-leave-active {
		transition: none;
	}

	.top-divider-enter-from,
	.top-divider-leave-to {
		opacity: 1;
		height: calc(1rem + 1px);
	}

	.quick-instance-enter-from,
	.quick-instance-leave-to {
		opacity: 1;
		transform: none;
		height: 3rem;
		margin-top: unset !important;
	}
}
</style>

<style lang="scss">
body.quick-instance-dragging,
body.quick-instance-dragging * {
	cursor: ns-resize !important;
}
</style>
