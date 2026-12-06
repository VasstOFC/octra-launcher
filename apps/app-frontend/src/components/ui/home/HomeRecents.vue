<script setup lang="ts">
import { Avatar, useRelativeTime } from '@lumen/ui'
import dayjs from 'dayjs'
import { RouterLink } from 'vue-router'

import { getInstanceIconUrl } from '@/helpers/instance'
import type { GameInstance } from '@/helpers/types'

defineProps<{
	instances: GameInstance[]
}>()

const formatRelativeTime = useRelativeTime({ numeric: 'auto', style: 'short' })
</script>

<template>
	<section v-if="instances.length > 0" class="recents" aria-label="Ostatnio grane">
		<RouterLink
			v-for="(instance, index) in instances"
			:key="instance.id"
			:to="`/instance/${encodeURIComponent(instance.id)}`"
			class="recents__card"
			:class="{ 'recents__card--dim': index > 0 }"
		>
			<Avatar
				class="!rounded-lg shrink-0"
				size="44px"
				:src="getInstanceIconUrl(instance.icon_path)"
				:tint-by="instance.id"
				alt=""
				no-shadow
			/>
			<span class="recents__text">
				<span class="recents__name">{{ instance.name }}</span>
				<span class="recents__meta">
					<span class="capitalize">{{ instance.loader }}</span>
					{{ instance.game_version }}
					<template v-if="instance.last_played">
						· {{ formatRelativeTime(dayjs(instance.last_played).toISOString()) }}
					</template>
				</span>
			</span>
		</RouterLink>
	</section>
</template>

<style scoped lang="scss">
.recents {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
	gap: 12px;
}

.recents__card {
	display: flex;
	align-items: center;
	gap: 12px;
	min-width: 0;
	padding: 12px 14px;
	border-radius: 14px;
	border: 1px solid var(--color-divider);
	background: var(--color-raised-bg, #222329);
	color: inherit;
	text-decoration: none;
	transition:
		opacity 0.15s ease,
		border-color 0.15s ease;

	&:hover,
	&:focus-visible {
		border-color: var(--color-brand);
		opacity: 1;
	}
}

.recents__card--dim {
	opacity: 0.6;
}

.recents__text {
	display: flex;
	flex-direction: column;
	min-width: 0;
}

.recents__name {
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
	font-weight: 600;
	color: var(--color-contrast);
}

.recents__meta {
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
	font-size: 12px;
	color: var(--color-secondary);
}
</style>
