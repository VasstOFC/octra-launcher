<script setup lang="ts">
import { ChevronDownIcon, DownloadIcon } from '@lumen/assets'
import { defineMessages, useVIntl } from '@lumen/ui'
import { computed, onMounted, ref } from 'vue'

import { useAppEvent } from '@/composables/use-app-event'
import { type LoadingBar, progress_bars_list } from '@/helpers/state'

const { formatMessage } = useVIntl()

const messages = defineMessages({
	title: { id: 'app.download-dock.title', defaultMessage: 'Downloads' },
	toggle: { id: 'app.download-dock.toggle', defaultMessage: 'Show download list' },
	more: { id: 'app.download-dock.more', defaultMessage: '+{count} more' },
	working: { id: 'app.download-dock.working', defaultMessage: 'Working…' },
})

const bars = ref<LoadingBar[]>([])
const expanded = ref(false)

// The app update has its own button in the top bar.
const HIDDEN_TYPES = ['launcher_update']

async function refresh() {
	try {
		const all = await progress_bars_list()
		bars.value = Object.values(all ?? {})
			.filter((bar) => bar && !HIDDEN_TYPES.includes(bar.bar_type?.type ?? ''))
			.sort((a, b) => `${a.loading_bar_uuid ?? a.id ?? ''}`.localeCompare(`${b.loading_bar_uuid ?? b.id ?? ''}`))
	} catch {
		bars.value = []
	}
}

onMounted(refresh)
useAppEvent('loading', refresh)

function label(bar: LoadingBar): string {
	return (
		bar.bar_type?.instance_name ??
		bar.bar_type?.pack_name ??
		bar.title ??
		bar.bar_type?.instance_id ??
		formatMessage(messages.title)
	)
}

function percent(bar: LoadingBar): number | null {
	if (!bar.total || bar.total <= 0) return null
	return Math.max(0, Math.min(100, Math.round(((bar.current ?? 0) / bar.total) * 100)))
}

const first = computed(() => bars.value[0])
const rest = computed(() => bars.value.length - 1)
const overall = computed(() => {
	const known = bars.value.map(percent).filter((value): value is number => value !== null)
	if (known.length === 0) return null
	return Math.round(known.reduce((sum, value) => sum + value, 0) / known.length)
})
</script>

<template>
	<div v-if="first" class="dock" role="status" aria-live="polite">
		<div v-if="expanded" class="dock__list">
			<div v-for="bar in bars" :key="`${bar.loading_bar_uuid ?? bar.id}`" class="dock__item">
				<div class="dock__item-head">
					<span class="dock__name">{{ label(bar) }}</span>
					<span class="dock__percent">{{ percent(bar) === null ? '' : `${percent(bar)}%` }}</span>
				</div>
				<p v-if="bar.message" class="dock__message">{{ bar.message }}</p>
				<div class="dock__track">
					<span class="dock__fill" :style="{ width: `${percent(bar) ?? 12}%` }" />
				</div>
			</div>
		</div>
		<button
			type="button"
			class="dock__bar"
			:aria-expanded="expanded"
			:aria-label="formatMessage(messages.toggle)"
			@click="expanded = !expanded"
		>
			<DownloadIcon class="dock__icon" aria-hidden="true" />
			<span class="dock__name">{{ label(first) }}</span>
			<span v-if="rest > 0" class="dock__more">{{ formatMessage(messages.more, { count: rest }) }}</span>
			<span class="dock__spacer" />
			<span class="dock__track dock__track--wide">
				<span class="dock__fill" :style="{ width: `${overall ?? 12}%` }" />
			</span>
			<span class="dock__percent">{{ overall === null ? formatMessage(messages.working) : `${overall}%` }}</span>
			<ChevronDownIcon class="dock__chevron" :class="{ 'dock__chevron--open': !expanded }" aria-hidden="true" />
		</button>
	</div>
</template>

<style scoped lang="scss">
.dock {
	position: fixed;
	z-index: 40;
	bottom: 0;
	left: var(--left-bar-width);
	right: var(--right-bar-width);
	display: flex;
	flex-direction: column;
	border-top: 1px solid var(--color-divider);
	background: color-mix(in srgb, var(--color-raised-bg, #222329) 94%, black);
	backdrop-filter: blur(12px);
}

.dock__bar {
	display: flex;
	align-items: center;
	gap: 12px;
	min-height: 44px;
	padding: 0 16px;
	border: 0;
	background: transparent;
	color: var(--color-contrast);
	font: inherit;
	font-size: 13px;
	cursor: pointer;
	text-align: left;

	&:focus-visible {
		outline: 2px solid var(--color-brand);
		outline-offset: -2px;
	}
}

.dock__icon {
	width: 16px;
	height: 16px;
	color: var(--color-brand);
	flex-shrink: 0;
}

.dock__name {
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
	font-weight: 600;
}

.dock__more,
.dock__percent {
	flex-shrink: 0;
	color: var(--color-secondary);
	font-variant-numeric: tabular-nums;
}

.dock__spacer {
	flex: 1;
}

.dock__track {
	display: block;
	height: 6px;
	border-radius: 999px;
	background: var(--color-button-bg, #2b2c33);
	overflow: hidden;
}

.dock__track--wide {
	width: min(260px, 30vw);
	flex-shrink: 0;
}

.dock__fill {
	display: block;
	height: 100%;
	border-radius: 999px;
	background: linear-gradient(90deg, #277a5c, #b4a0ea);
	transition: width 0.3s ease;
}

.dock__chevron {
	width: 16px;
	height: 16px;
	flex-shrink: 0;
	color: var(--color-secondary);
	transition: transform 0.2s ease;
}

.dock__chevron--open {
	transform: rotate(180deg);
}

.dock__list {
	display: flex;
	flex-direction: column;
	gap: 12px;
	max-height: 40vh;
	overflow-y: auto;
	padding: 14px 16px 6px;
}

.dock__item-head {
	display: flex;
	justify-content: space-between;
	gap: 12px;
	font-size: 13px;
	color: var(--color-contrast);
}

.dock__message {
	margin: 2px 0 6px;
	font-size: 12px;
	color: var(--color-secondary);
}

.dock__item .dock__track {
	margin-top: 6px;
}

@media (prefers-reduced-motion: reduce) {
	.dock__fill,
	.dock__chevron {
		transition: none;
	}
}
</style>
