<script setup lang="ts">
import { PlayIcon } from '@lumen/assets'
import { Avatar, defineMessages, injectNotificationManager, useRelativeTime, useVIntl } from '@lumen/ui'
import dayjs from 'dayjs'
import { computed, onMounted, ref } from 'vue'

import type { GameInstance } from '@/helpers/types'
import {
	get_recent_worlds,
	type ServerWorld,
	start_join_server,
	type WorldWithInstance,
} from '@/helpers/worlds'

const props = defineProps<{
	instances: GameInstance[]
}>()

const { formatMessage } = useVIntl()
const { handleError } = injectNotificationManager()
const formatRelativeTime = useRelativeTime({ numeric: 'auto', style: 'short' })

const messages = defineMessages({
	heading: { id: 'app.home.servers.heading', defaultMessage: 'Jump back into a server' },
	join: { id: 'app.home.servers.join', defaultMessage: 'Join' },
	joining: { id: 'app.home.servers.joining', defaultMessage: 'Starting…' },
})

type RecentServer = WorldWithInstance & ServerWorld

const servers = ref<RecentServer[]>([])
const joiningKey = ref<string | null>(null)

onMounted(async () => {
	try {
		const worlds = await get_recent_worlds(12, ['normal', 'favorite'])
		servers.value = worlds
			.filter((world): world is RecentServer => world.type === 'server')
			.slice(0, 3)
	} catch {
		servers.value = []
	}
})

const instanceNames = computed(
	() => new Map(props.instances.map((instance) => [instance.id, instance.name])),
)

function keyOf(server: RecentServer): string {
	return `${server.instance_id}:${server.address}`
}

async function join(server: RecentServer) {
	joiningKey.value = keyOf(server)
	try {
		await start_join_server(server.instance_id, server.address)
	} catch (error) {
		handleError(error as Error)
	} finally {
		joiningKey.value = null
	}
}
</script>

<template>
	<section v-if="servers.length > 0" class="servers" :aria-label="formatMessage(messages.heading)">
		<h2 class="servers__heading">{{ formatMessage(messages.heading) }}</h2>
		<div class="servers__row">
			<article
				v-for="(server, index) in servers"
				:key="keyOf(server)"
				class="servers__card"
				:class="{ 'servers__card--dim': index > 0 }"
			>
				<Avatar
					class="!rounded-lg shrink-0"
					size="44px"
					:src="server.icon"
					:tint-by="server.address"
					alt=""
					no-shadow
				/>
				<div class="servers__text">
					<span class="servers__name">{{ server.name }}</span>
					<span class="servers__meta">
						{{ server.address }}
						<template v-if="instanceNames.get(server.instance_id)">
							· {{ instanceNames.get(server.instance_id) }}
						</template>
						<template v-if="server.last_played">
							· {{ formatRelativeTime(dayjs(server.last_played).toISOString()) }}
						</template>
					</span>
				</div>
				<button
					type="button"
					class="servers__join"
					:disabled="joiningKey === keyOf(server)"
					@click="join(server)"
				>
					<PlayIcon class="size-4" aria-hidden="true" />
					{{ joiningKey === keyOf(server) ? formatMessage(messages.joining) : formatMessage(messages.join) }}
				</button>
			</article>
		</div>
	</section>
</template>

<style scoped lang="scss">
.servers {
	display: flex;
	flex-direction: column;
	gap: 10px;
}

.servers__heading {
	margin: 0;
	font-size: 13px;
	font-weight: 600;
	letter-spacing: 0.08em;
	text-transform: uppercase;
	color: var(--color-secondary);
}

.servers__row {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
	gap: 12px;
}

.servers__card {
	display: flex;
	align-items: center;
	gap: 12px;
	min-width: 0;
	padding: 12px 14px;
	border-radius: 14px;
	border: 1px solid var(--color-divider);
	background: var(--color-raised-bg, #222329);
	transition: opacity 0.15s ease;

	&:hover,
	&:focus-within {
		opacity: 1;
	}
}

.servers__card--dim {
	opacity: 0.55;
}

.servers__text {
	display: flex;
	flex: 1;
	flex-direction: column;
	min-width: 0;
}

.servers__name {
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
	font-weight: 600;
	color: var(--color-contrast);
}

.servers__meta {
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
	font-size: 12px;
	color: var(--color-secondary);
}

.servers__join {
	display: inline-flex;
	align-items: center;
	gap: 6px;
	min-height: 36px;
	padding: 0 14px;
	border: 0;
	border-radius: 10px;
	background: var(--color-brand);
	color: var(--color-accent-contrast, #17181c);
	font: inherit;
	font-size: 13px;
	font-weight: 600;
	cursor: pointer;

	&:disabled {
		opacity: 0.6;
		cursor: default;
	}

	&:focus-visible {
		outline: 2px solid var(--color-contrast);
		outline-offset: 2px;
	}
}
</style>
