<script setup lang="ts">
import { defineMessages, useVIntl } from '@lumen/ui'
import { onMounted, ref } from 'vue'

import { SettingsGroup, SettingsRow } from '@/components/ui/settings/_shared'
import { useAppSettings } from '@/composables/use-app-settings.ts'
import { type AccentId, ACCENTS, getAccent, setAccent } from '@/helpers/accent'
import { get, set } from '@/helpers/settings.ts'

const { formatMessage } = useVIntl()
const appSettings = useAppSettings()

const messages = defineMessages({
	accentGroup: { id: 'app.settings.colors.accent.group', defaultMessage: 'Accent colour' },
	accentDescription: {
		id: 'app.settings.colors.accent.description',
		defaultMessage: 'Changes buttons, highlights and progress bars. Applies immediately.',
	},
	malvo: { id: 'app.settings.colors.accent.malvo', defaultMessage: 'Malvo (lavender and green)' },
	lawenda: { id: 'app.settings.colors.accent.lawenda', defaultMessage: 'Lavender' },
	zielen: { id: 'app.settings.colors.accent.zielen', defaultMessage: 'Bottle green' },
	blekit: { id: 'app.settings.colors.accent.blekit', defaultMessage: 'Electric blue' },
	layoutGroup: { id: 'app.settings.colors.layout.group', defaultMessage: 'Library layout' },
	layoutTitle: { id: 'app.settings.colors.layout.title', defaultMessage: 'Instance view' },
	layoutDescription: {
		id: 'app.settings.colors.layout.description',
		defaultMessage: 'Cover cards with a large image, or a compact list.',
	},
	layoutCovers: { id: 'app.settings.colors.layout.covers', defaultMessage: 'Covers' },
	layoutList: { id: 'app.settings.colors.layout.list', defaultMessage: 'List' },
	saved: { id: 'app.settings.saved', defaultMessage: 'Saved' },
})

const accent = ref<AccentId>(getAccent())
const compact = ref(appSettings.getFeatureFlag('compact_instance_cards'))
const savedHint = ref(false)
let hintTimer: number | undefined

function flashSaved() {
	savedHint.value = true
	window.clearTimeout(hintTimer)
	hintTimer = window.setTimeout(() => (savedHint.value = false), 1500)
}

function pickAccent(id: AccentId) {
	accent.value = id
	setAccent(id)
	flashSaved()
}

async function pickLayout(useCompact: boolean) {
	compact.value = useCompact
	appSettings.featureFlags.compact_instance_cards = useCompact
	const settings = await get()
	settings.feature_flags = { ...settings.feature_flags, compact_instance_cards: useCompact }
	await set(settings)
	flashSaved()
}

onMounted(() => {
	compact.value = appSettings.getFeatureFlag('compact_instance_cards')
})
</script>

<template>
	<div class="flex flex-col gap-2">
		<SettingsGroup
			:label="formatMessage(messages.accentGroup)"
			:description="formatMessage(messages.accentDescription)"
		>
			<div class="accent-grid" role="radiogroup" :aria-label="formatMessage(messages.accentGroup)">
				<button
					v-for="option in ACCENTS"
					:key="option.id"
					type="button"
					role="radio"
					:aria-checked="accent === option.id"
					class="accent-card"
					:class="{ 'accent-card--active': accent === option.id }"
					@click="pickAccent(option.id)"
				>
					<span class="accent-card__swatch">
						<span :style="{ background: option.swatch[0] }" />
						<span :style="{ background: option.swatch[1] }" />
					</span>
					<span class="accent-card__label">{{ formatMessage(messages[option.id]) }}</span>
				</button>
			</div>
		</SettingsGroup>

		<SettingsGroup :label="formatMessage(messages.layoutGroup)">
			<SettingsRow
				control-id="library-layout"
				:title="formatMessage(messages.layoutTitle)"
				:description="formatMessage(messages.layoutDescription)"
			>
				<div class="segmented" role="radiogroup" :aria-label="formatMessage(messages.layoutTitle)">
					<button
						type="button"
						role="radio"
						:aria-checked="!compact"
						class="segmented__item"
						:class="{ 'segmented__item--active': !compact }"
						@click="pickLayout(false)"
					>
						{{ formatMessage(messages.layoutCovers) }}
					</button>
					<button
						type="button"
						role="radio"
						:aria-checked="compact"
						class="segmented__item"
						:class="{ 'segmented__item--active': compact }"
						@click="pickLayout(true)"
					>
						{{ formatMessage(messages.layoutList) }}
					</button>
				</div>
			</SettingsRow>
		</SettingsGroup>

		<p class="saved-hint" :class="{ 'saved-hint--visible': savedHint }" role="status">
			{{ savedHint ? formatMessage(messages.saved) : '' }}
		</p>
	</div>
</template>

<style scoped lang="scss">
.accent-grid {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
	gap: 12px;
	padding: 0 12px;
}

.accent-card {
	display: flex;
	flex-direction: column;
	gap: 10px;
	padding: 12px;
	border-radius: 14px;
	border: 1px solid var(--surface-5);
	background: var(--surface-3);
	color: var(--color-contrast);
	font: inherit;
	font-size: 13px;
	text-align: left;
	cursor: pointer;

	&:hover {
		border-color: var(--color-brand);
	}

	&:focus-visible {
		outline: 2px solid var(--color-brand);
		outline-offset: 2px;
	}
}

.accent-card--active {
	border-color: var(--color-brand);
	box-shadow: 0 0 0 1px var(--color-brand);
}

.accent-card__swatch {
	display: flex;
	height: 44px;
	border-radius: 10px;
	overflow: hidden;

	span {
		flex: 1;
	}
}

.segmented {
	display: inline-flex;
	padding: 3px;
	border-radius: 12px;
	background: var(--surface-3);
	border: 1px solid var(--surface-5);
}

.segmented__item {
	min-height: 36px;
	padding: 0 16px;
	border: 0;
	border-radius: 9px;
	background: transparent;
	color: var(--color-secondary);
	font: inherit;
	font-size: 13px;
	font-weight: 600;
	cursor: pointer;

	&:focus-visible {
		outline: 2px solid var(--color-brand);
		outline-offset: 1px;
	}
}

.segmented__item--active {
	background: var(--color-brand);
	color: #17181c;
}

.saved-hint {
	min-height: 1.25rem;
	margin: 0;
	padding: 0 12px;
	font-size: 12px;
	color: var(--color-brand);
	opacity: 0;
	transition: opacity 0.2s ease;
}

.saved-hint--visible {
	opacity: 1;
}
</style>
