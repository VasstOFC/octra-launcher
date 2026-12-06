<script setup lang="ts">
import { PlayIcon, SpinnerIcon, StopCircleIcon } from '@lumen/assets'
import {
	Button,
	defineMessages,
	injectNotificationManager,
	useRelativeTime,
	useVIntl,
} from '@lumen/ui'
import dayjs from 'dayjs'
import { computed, inject, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { useAppEvent } from '@/composables/use-app-event'
import { handleSevereError } from '@/composables/use-error.js'
import { trackEvent } from '@/helpers/analytics'
import { getInstanceIconUrl, kill, run } from '@/helpers/instance'
import { get_by_instance_id } from '@/helpers/process'
import type { GameInstance } from '@/helpers/types'

const props = defineProps<{
	instance: GameInstance | null
}>()

const { handleError } = injectNotificationManager()
const { formatMessage } = useVIntl()
const formatRelativeTime = useRelativeTime({ numeric: 'auto', style: 'short' })
const router = useRouter()
const showCreationModal = inject<() => void>('showCreationModal')

const playing = ref(false)
const loading = ref(false)
const currentEvent = ref<'installing' | 'launched' | 'finished' | null>(null)

const messages = defineMessages({
	continue: {
		id: 'app.home.continue.title',
		defaultMessage: 'Continue',
	},
	play: {
		id: 'app.home.continue.play',
		defaultMessage: 'Play',
	},
	stop: {
		id: 'app.home.continue.stop',
		defaultMessage: 'Stop',
	},
	loading: {
		id: 'app.home.continue.loading',
		defaultMessage: 'Starting…',
	},
	played: {
		id: 'app.home.continue.played',
		defaultMessage: 'Last played {relativeTime}',
	},
	neverPlayed: {
		id: 'app.home.continue.never-played',
		defaultMessage: 'Ready to play',
	},
	openInstance: {
		id: 'app.home.continue.open',
		defaultMessage: 'Open {name}',
	},
	empty: {
		id: 'app.home.continue.empty',
		defaultMessage: 'Create an instance to start playing.',
	},
	emptyCta: {
		id: 'app.home.continue.empty-cta',
		defaultMessage: 'Create instance',
	},
})

const iconSrc = computed(() =>
	props.instance ? getInstanceIconUrl(props.instance.icon_path) : undefined,
)
const installing = computed(() => props.instance?.install_stage.includes('installing') ?? false)
const modLoading = computed(
	() =>
		loading.value ||
		currentEvent.value === 'installing' ||
		(currentEvent.value === 'launched' && !playing.value),
)
const statusLine = computed(() => {
	if (!props.instance) return formatMessage(messages.empty)
	if (props.instance.last_played) {
		return formatMessage(messages.played, {
			relativeTime: formatRelativeTime(dayjs(props.instance.last_played).toISOString()),
		})
	}
	return formatMessage(messages.neverPlayed)
})
const metaLine = computed(() => {
	if (!props.instance) return ''
	return `${props.instance.loader} ${props.instance.game_version}`
})
const playtimeTag = computed(() => {
	const playtime = props.instance?.playtime
	if (!playtime) return null
	const hours = Math.floor(playtime / 3600)
	const minutes = Math.floor((playtime % 3600) / 60)
	if (hours > 0) return `${hours}h ${minutes}m`
	return `${minutes}m`
})

async function checkProcess() {
	if (!props.instance) {
		playing.value = false
		return
	}
	const runningProcesses = (await get_by_instance_id(props.instance.id).catch(handleError)) ?? []
	playing.value = runningProcesses.length > 0
}

async function play() {
	if (!props.instance || props.instance.quarantined) return
	loading.value = true
	await run(props.instance.id)
		.catch((err) => handleSevereError(err, { instanceId: props.instance!.id }))
		.finally(() => {
			trackEvent('InstanceStart', {
				loader: props.instance!.loader,
				game_version: props.instance!.game_version,
				source: 'HomeContinue',
			})
		})
	loading.value = false
}

async function stop() {
	if (!props.instance) return
	playing.value = false
	await kill(props.instance.id).catch(handleError)
	trackEvent('InstanceStop', {
		loader: props.instance.loader,
		game_version: props.instance.game_version,
		source: 'HomeContinue',
	})
}

function openInstance() {
	if (!props.instance) return
	void router.push(`/instance/${encodeURIComponent(props.instance.id)}`)
}

useAppEvent('process', (event) => {
	if (props.instance && event.instance_id === props.instance.id) {
		currentEvent.value = event.event
		playing.value = event.event === 'launched'
	}
})

watch(
	() => props.instance?.id,
	() => {
		currentEvent.value = null
		void checkProcess()
	},
)

onMounted(() => {
	void checkProcess()
})
</script>

<template>
	<section class="hero" :aria-label="formatMessage(messages.continue)">
		<div v-if="instance" class="hero__body">
			<div aria-hidden="true" class="hero__art">
				<img v-if="iconSrc" :src="iconSrc" alt="" />
				<span v-else class="hero__art-fallback" />
			</div>
			<div class="hero__content">
				<p class="hero__kicker">{{ formatMessage(messages.continue) }}</p>
				<button
					type="button"
					class="hero__title"
					:aria-label="formatMessage(messages.openInstance, { name: instance.name })"
					@click="openInstance"
				>
					{{ instance.name }}
				</button>
				<p class="hero__status">{{ statusLine }}</p>
				<div class="hero__tags">
					<span class="hero__tag capitalize">{{ metaLine }}</span>
					<span v-if="playtimeTag" class="hero__tag">{{ playtimeTag }}</span>
				</div>
				<div class="hero__actions">
					<Button
						v-if="playing"
						type="colored"
						color="red"
						size="lg"
						class="!shadow-none"
						@click="stop"
					>
						<StopCircleIcon />
						{{ formatMessage(messages.stop) }}
					</Button>
					<Button
						v-else-if="modLoading || installing"
						type="colored"
						color="brand"
						size="lg"
						class="!shadow-none"
						disabled
					>
						<SpinnerIcon class="animate-spin" />
						{{ formatMessage(messages.loading) }}
					</Button>
					<Button
						v-else-if="!instance.quarantined"
						type="colored"
						color="brand"
						size="lg"
						class="!shadow-none"
						@click="play"
						@mouseenter="checkProcess"
					>
						<PlayIcon class="translate-x-px" />
						{{ formatMessage(messages.play) }}
					</Button>
				</div>
			</div>
		</div>
		<p v-else class="m-0 flex flex-wrap items-center gap-3 text-sm text-secondary">
			<span>{{ formatMessage(messages.empty) }}</span>
			<Button
				type="colored"
				color="brand"
				size="sm"
				class="!shadow-none"
				@click="showCreationModal?.()"
			>
				{{ formatMessage(messages.emptyCta) }}
			</Button>
		</p>
	</section>
</template>

<style scoped lang="scss">
.hero {
	position: relative;
	overflow: hidden;
	border-radius: 20px;
	border: 1px solid var(--color-divider);
	background: var(--color-raised-bg, #222329);
	min-height: 220px;
}

.hero__body {
	position: relative;
	display: flex;
	min-height: 220px;
}

.hero__art {
	position: absolute;
	inset: 0 0 0 38%;
	overflow: hidden;
	mask-image: linear-gradient(to right, transparent 0%, black 55%);
	-webkit-mask-image: linear-gradient(to right, transparent 0%, black 55%);

	img {
		width: 100%;
		height: 100%;
		object-fit: cover;
		filter: saturate(0.9) brightness(0.8);
	}
}

.hero__art-fallback {
	display: block;
	width: 100%;
	height: 100%;
	background: linear-gradient(135deg, #332c47 0%, #1f6149 100%);
}

.hero__content {
	position: relative;
	z-index: 1;
	display: flex;
	flex-direction: column;
	align-items: flex-start;
	justify-content: flex-end;
	gap: 6px;
	padding: 28px 32px;
	max-width: 62%;
}

.hero__kicker {
	margin: 0;
	font-size: 12px;
	font-weight: 600;
	letter-spacing: 0.12em;
	text-transform: uppercase;
	color: var(--color-brand);
}

.hero__title {
	margin: 0;
	padding: 0;
	border: 0;
	background: transparent;
	cursor: pointer;
	text-align: left;
	font: inherit;
	font-size: 32px;
	font-weight: 700;
	letter-spacing: -0.02em;
	line-height: 1.1;
	color: var(--color-contrast);

	&:hover {
		text-decoration: underline;
		text-underline-offset: 4px;
	}

	&:focus-visible {
		outline: 2px solid var(--color-brand);
		outline-offset: 4px;
		border-radius: 6px;
	}
}

.hero__status {
	margin: 0;
	font-size: 14px;
	color: var(--color-secondary);
}

.hero__tags {
	display: flex;
	flex-wrap: wrap;
	gap: 6px;
	margin-top: 4px;
}

.hero__tag {
	border-radius: 999px;
	border: 1px solid var(--color-divider);
	padding: 2px 10px;
	font-size: 12px;
	color: var(--color-secondary);
}

.hero__actions {
	display: flex;
	margin-top: 14px;
}

.hero__actions :deep(.btn) {
	min-width: 9rem;
}

@media (max-width: 720px) {
	.hero__content {
		max-width: 100%;
	}
}
</style>
