<script setup lang="ts">
import {
	CoffeeIcon,
	FolderOpenIcon,
	PaintbrushIcon,
	PaletteIcon,
	RefreshCwIcon,
	RocketIcon,
	Settings2Icon,
	ShieldIcon,
	ToggleRightIcon,
	UserIcon,
} from '@lumen/assets'
import {
	Button,
	commonMessages,
	commonSettingsMessages,
	defineMessage,
	defineMessages,
	injectNotificationManager,
	ProgressBar,
	TabbedModal,
	UnsavedChangesPopup,
	useVIntl,
} from '@lumen/ui'
import { getVersion } from '@tauri-apps/api/app'
import { platform as getOsPlatform, version as getOsVersion } from '@tauri-apps/plugin-os'
import { computed, provide, ref, watch } from 'vue'

import LumenMark from '@/components/brand/LumenMark.vue'
import AccountsSettings from '@/components/ui/settings/account/AccountsSettings.vue'
import PrivacySettings from '@/components/ui/settings/account/PrivacySettings.vue'
import AccentSettings from '@/components/ui/settings/display/AccentSettings.vue'
import AppearanceSettings from '@/components/ui/settings/display/AppearanceSettings.vue'
import BehaviorSettings from '@/components/ui/settings/display/BehaviorSettings.vue'
import FeatureFlagSettings from '@/components/ui/settings/display/FeatureFlagSettings.vue'
import UpdatesSettings from '@/components/ui/settings/display/UpdatesSettings.vue'
import InstancesSyncedSettings from '@/components/ui/settings/instances/InstancesSyncedSettings.vue'
import JavaSettings from '@/components/ui/settings/instances/JavaSettings.vue'
import LaunchDefaultsSettings from '@/components/ui/settings/instances/LaunchDefaultsSettings.vue'
import ResourceManagementSettings from '@/components/ui/settings/instances/ResourceManagementSettings.vue'
import { useAppSettings } from '@/composables/use-app-settings.ts'
import { get, set } from '@/helpers/settings.ts'
import {
	appSettingsModalContextKey,
	type UnsavedChangesController,
} from '@/providers/app-settings-modal'
import {
	appUpdateState,
	checkForAppUpdatesManually,
	type ManualUpdateCheckResult,
} from '@/providers/app-update.ts'
import { injectAppUpdateDownloadProgress } from '@/providers/download-progress.ts'

// TODO: Apply COMPONENT_STRUCTURE.md here and extract out common setting option components
const appSettings = useAppSettings()

const { formatMessage } = useVIntl()

const devModeCounter = ref(0)

const developerModeEnabled = defineMessage({
	id: 'app.settings.developer-mode-enabled',
	defaultMessage: 'Developer mode enabled.',
})

const tabCategories = defineMessages({
	look: {
		id: 'app.settings.sidebar.label.look',
		defaultMessage: 'Look',
	},
	app: {
		id: 'app.settings.sidebar.label.app',
		defaultMessage: 'App',
	},
	accounts: {
		id: 'app.settings.sidebar.label.accounts',
		defaultMessage: 'Accounts and privacy',
	},
	game: {
		id: 'app.settings.sidebar.label.game',
		defaultMessage: 'Game',
	},
	advanced: {
		id: 'app.settings.sidebar.label.advanced',
		defaultMessage: 'Advanced',
	},
})

const tabs = [
	{
		name: defineMessage({ id: 'app.settings.tabs.appearance', defaultMessage: 'Appearance' }),
		category: tabCategories.look,
		icon: PaintbrushIcon,
		content: AppearanceSettings,
		keywords: 'motyw theme ciemny jasny oled okno natywne',
	},
	{
		name: defineMessage({ id: 'app.settings.tabs.colors', defaultMessage: 'Colours' }),
		category: tabCategories.look,
		icon: PaletteIcon,
		content: AccentSettings,
		keywords: 'kolor akcent lawenda zieleń niebieski układ biblioteka okładki lista accent layout',
	},
	{
		name: defineMessage({ id: 'app.settings.tabs.behavior', defaultMessage: 'Behavior' }),
		category: tabCategories.app,
		icon: Settings2Icon,
		content: BehaviorSettings,
		keywords: 'zachowanie discord start minimalizuj ostrzeżenia czas gry behavior',
	},
	{
		name: defineMessage({ id: 'app.settings.tabs.updates', defaultMessage: 'Updates and help' }),
		category: tabCategories.app,
		icon: RefreshCwIcon,
		content: UpdatesSettings,
		keywords: 'aktualizacje kanał insider stabilny wersja logi diagnostyka kopie zapasowe update channel',
	},
	{
		name: defineMessage({ id: 'app.settings.tabs.accounts', defaultMessage: 'Accounts' }),
		category: tabCategories.accounts,
		icon: UserIcon,
		content: AccountsSettings,
		keywords: 'konta microsoft offline logowanie account',
	},
	{
		name: defineMessage({ id: 'app.settings.tabs.privacy', defaultMessage: 'Privacy' }),
		category: tabCategories.accounts,
		icon: ShieldIcon,
		content: PrivacySettings,
		keywords: 'prywatność dane telemetria privacy',
	},
	{
		name: defineMessage({ id: 'app.settings.tabs.launch', defaultMessage: 'Launch' }),
		category: tabCategories.game,
		icon: RocketIcon,
		content: LaunchDefaultsSettings,
		keywords: 'uruchamianie ram pamięć java argumenty rozdzielczość hooki launch memory',
	},
	{
		name: defineMessage({ id: 'app.settings.tabs.sync', defaultMessage: 'Sync' }),
		category: tabCategories.game,
		icon: RefreshCwIcon,
		content: InstancesSyncedSettings,
		keywords: 'synchronizacja opcje sync',
	},
	{
		name: defineMessage({ id: 'app.settings.tabs.java-installations', defaultMessage: 'Java' }),
		category: tabCategories.game,
		icon: CoffeeIcon,
		content: JavaSettings,
		keywords: 'java instalacje wersje jre',
	},
	{
		name: defineMessage({ id: 'app.settings.tabs.storage', defaultMessage: 'Storage' }),
		category: tabCategories.game,
		icon: FolderOpenIcon,
		content: ResourceManagementSettings,
		keywords: 'dysk miejsce folder dane pamięć podręczna cache storage',
	},
	{
		name: commonSettingsMessages.featureFlags,
		category: tabCategories.advanced,
		icon: ToggleRightIcon,
		content: FeatureFlagSettings,
		developerOnly: true,
		keywords: 'flagi funkcje developer',
	},
]

const searchQuery = ref('')

const availableTabs = computed(() => {
	const visible = tabs.filter((tab) => !tab.developerOnly || appSettings.devMode)
	const query = searchQuery.value.trim().toLowerCase()
	if (!query) {
		return visible
	}
	const matches = visible.filter((tab) =>
		`${formatMessage(tab.name)} ${formatMessage(tab.category)} ${tab.keywords}`
			.toLowerCase()
			.includes(query),
	)
	// Never leave the modal without tabs: show everything when nothing matches.
	return matches.length > 0 ? matches : visible
})

const noSearchMatches = computed(() => {
	const query = searchQuery.value.trim().toLowerCase()
	return (
		query.length > 0 &&
		!tabs.some((tab) =>
			`${formatMessage(tab.name)} ${formatMessage(tab.category)} ${tab.keywords}`
				.toLowerCase()
				.includes(query),
		)
	)
})

const modal = ref<InstanceType<typeof TabbedModal> | null>(null)
const unsavedChangesPopup = ref<{ nudge: () => void } | null>(null)
const unsavedChangesController = ref<UnsavedChangesController | null>(null)
const emptyUnsavedChangesState: Record<string, unknown> = {}
const originalUnsavedChangesState = computed(
	() => unsavedChangesController.value?.getOriginal() ?? emptyUnsavedChangesState,
)
const modifiedUnsavedChangesState = computed(
	() => unsavedChangesController.value?.getModified() ?? emptyUnsavedChangesState,
)
const savingUnsavedChanges = computed(() => unsavedChangesController.value?.isSaving() ?? false)
const hasUnsavedChanges = computed(
	() =>
		(unsavedChangesController.value?.hasChanges() ?? false) ||
		(unsavedChangesController.value?.isSaving() ?? false),
)

function canLeaveCurrentTab(): boolean {
	if (
		!unsavedChangesController.value?.hasChanges() &&
		!unsavedChangesController.value?.isSaving()
	) {
		return true
	}
	unsavedChangesPopup.value?.nudge()
	return false
}

function close(): boolean {
	return modal.value?.hide() ?? false
}

function registerUnsavedChangesController(controller: UnsavedChangesController | null): void {
	unsavedChangesController.value = controller
}

provide(appSettingsModalContextKey, {
	close,
	registerUnsavedChangesController,
})

function resetUnsavedChanges(): void {
	unsavedChangesController.value?.reset()
}

function saveUnsavedChanges(): void {
	void unsavedChangesController.value?.save()
}

function showTab(content: (typeof tabs)[number]['content']): void {
	const tabIndex = availableTabs.value.findIndex((tab) => tab.content === content)
	if (tabIndex >= 0) {
		modal.value?.setTab(tabIndex)
	}
	modal.value?.show()
}

function show() {
	modal.value?.show()
}

function showFeatureFlags(): void {
	showTab(FeatureFlagSettings)
}

function showAccount(): void {
	showTab(AccountsSettings)
}

function showSyncedOptions(): void {
	showTab(InstancesSyncedSettings)
}

function showLaunchDefaults(): void {
	showTab(LaunchDefaultsSettings)
}

defineExpose({
	show,
	showFeatureFlags,
	showAccount,
	showSyncedOptions,
	showLaunchDefaults,
})

const { progress, version: downloadingVersion } = injectAppUpdateDownloadProgress()
const { handleError, addNotification } = injectNotificationManager()
const { availableUpdate } = appUpdateState

const version = await getVersion()
const osPlatform = getOsPlatform()
const osVersion = getOsVersion()
const settings = ref(await get())
const checkingForUpdates = ref(false)

watch(
	settings,
	async () => {
		await set(settings.value)
	},
	{ deep: true },
)

function devModeCount() {
	devModeCounter.value++
	if (devModeCounter.value > 5) {
		const selectedTab = modal.value ? availableTabs.value[modal.value.selectedTab] : undefined

		appSettings.devMode = !appSettings.devMode
		settings.value.developer_mode = !!appSettings.devMode
		devModeCounter.value = 0

		if (modal.value) {
			const selectedTabIndex = selectedTab ? availableTabs.value.indexOf(selectedTab) : -1
			modal.value.setTab(selectedTabIndex >= 0 ? selectedTabIndex : 0)
		}
	}
}

const messages = defineMessages({
	searchPlaceholder: {
		id: 'app.settings.search.placeholder',
		defaultMessage: 'Search settings',
	},
	searchNoMatches: {
		id: 'app.settings.search.no-matches',
		defaultMessage: 'Nothing found',
	},
	downloading: {
		id: 'app.settings.downloading',
		defaultMessage: 'Downloading v{version}',
	},
	appVersion: {
		id: 'app.settings.app-version',
		defaultMessage: 'Malvo App {version}',
	},
	macos: {
		id: 'app.settings.operating-system.macos',
		defaultMessage: 'macOS',
	},
	windows10: {
		id: 'app.settings.operating-system.windows-10',
		defaultMessage: 'Windows 10',
	},
	windows11: {
		id: 'app.settings.operating-system.windows-11',
		defaultMessage: 'Windows 11',
	},
	developerModeButtonLabel: {
		id: 'app.settings.developer-mode-button.label',
		defaultMessage: 'Toggle developer mode',
	},
	checkForUpdates: {
		id: 'app.settings.check-for-updates',
		defaultMessage: 'Check for updates',
	},
	checkingForUpdates: {
		id: 'app.settings.checking-for-updates',
		defaultMessage: 'Checking for updates…',
	},
	updatesDisabled: {
		id: 'app.settings.updates-disabled',
		defaultMessage: 'Automatic updates are only available in release builds.',
	},
	updateAlreadyLatest: {
		id: 'app.settings.update-already-latest',
		defaultMessage: 'You are on the latest version.',
	},
	updateAvailable: {
		id: 'app.settings.update-available',
		defaultMessage: 'Version {version} is available.',
	},
	updateCheckFailed: {
		id: 'app.settings.update-check-failed',
		defaultMessage: 'Could not check for updates. Try again later.',
	},
})

function windowsBuildNumber(raw: string): number {
	const build = Number.parseInt(raw.split('.')[2] ?? '', 10)
	return Number.isFinite(build) ? build : 0
}

const osLabel = computed(() => {
	if (osPlatform === 'macos') {
		return formatMessage(messages.macos)
	}
	if (osPlatform === 'windows') {
		return formatMessage(
			windowsBuildNumber(osVersion) >= 22000 ? messages.windows11 : messages.windows10,
		)
	}
	return osPlatform
})

async function handleCheckForUpdates() {
	if (checkingForUpdates.value) {
		return
	}

	checkingForUpdates.value = true
	let result: ManualUpdateCheckResult = 'error'

	try {
		result = await checkForAppUpdatesManually()
	} catch (error) {
		handleError(error)
	} finally {
		checkingForUpdates.value = false
	}

	if (result === 'disabled') {
		addNotification({
			type: 'info',
			title: formatMessage(messages.checkForUpdates),
			text: formatMessage(messages.updatesDisabled),
		})
		return
	}

	if (result === 'latest') {
		addNotification({
			type: 'success',
			title: formatMessage(messages.checkForUpdates),
			text: formatMessage(messages.updateAlreadyLatest),
		})
		return
	}

	if (result === 'error') {
		handleError(formatMessage(messages.updateCheckFailed))
		return
	}

	const updateVersion = availableUpdate.value?.version
	if (updateVersion) {
		addNotification({
			type: 'info',
			title: formatMessage(messages.checkForUpdates),
			text: formatMessage(messages.updateAvailable, { version: updateVersion }),
		})
	}
}
</script>
<template>
	<TabbedModal
		ref="modal"
		:tabs="availableTabs"
		:width="'min(1080px, calc(100vw - 4rem))'"
		:before-hide="canLeaveCurrentTab"
		:before-tab-change="canLeaveCurrentTab"
		:floating-action-bar-shown="hasUnsavedChanges"
		variant="emberslot"
		nav-layout="side"
	>
		<template #title>
			<span class="flex flex-wrap items-center gap-4">
				<span class="text-2xl font-semibold text-contrast">
					{{ formatMessage(commonMessages.settingsLabel) }}
				</span>
				<input
					v-model="searchQuery"
					type="search"
					class="settings-search"
					:placeholder="formatMessage(messages.searchPlaceholder)"
					:aria-label="formatMessage(messages.searchPlaceholder)"
				/>
				<span v-if="noSearchMatches" class="text-sm text-secondary" role="status">
					{{ formatMessage(messages.searchNoMatches) }}
				</span>
			</span>
		</template>
		<template #floating-action-bar>
			<UnsavedChangesPopup
				ref="unsavedChangesPopup"
				:original="originalUnsavedChangesState"
				:modified="modifiedUnsavedChangesState"
				:saving="savingUnsavedChanges"
				inline
				@reset="resetUnsavedChanges"
				@save="saveUnsavedChanges"
			/>
		</template>
		<template #footer>
			<div class="app-settings-modal__footer mt-auto text-secondary text-sm">
				<div class="mb-3">
					<template v-if="progress > 0 && progress < 1">
						<p class="m-0 mb-2">
							{{ formatMessage(messages.downloading, { version: downloadingVersion }) }}
						</p>
						<ProgressBar :progress="progress" />
					</template>
				</div>
				<p v-if="appSettings.devMode" class="text-brand font-semibold m-0 mb-2">
					{{ formatMessage(developerModeEnabled) }}
				</p>
				<div class="flex flex-wrap items-center gap-3">
					<button
						:aria-label="formatMessage(messages.developerModeButtonLabel)"
						class="p-0 m-0 bg-transparent border-none cursor-pointer button-animation"
						:class="{
							'text-brand': appSettings.devMode,
							'text-secondary': !appSettings.devMode,
						}"
						@click="devModeCount"
					>
						<LumenMark aria-hidden="true" class="h-6 w-6" />
					</button>
					<div class="min-w-0">
						<p class="m-0">
							{{ formatMessage(messages.appVersion, { version }) }}
						</p>
						<p class="m-0">
							{{ osLabel }}
						</p>
					</div>
					<Button
						size="sm"
						type="outlined"
						:disabled="checkingForUpdates"
						@click="handleCheckForUpdates"
					>
						<RefreshCwIcon :class="{ 'animate-spin': checkingForUpdates }" />
						{{
							checkingForUpdates
								? formatMessage(messages.checkingForUpdates)
								: formatMessage(messages.checkForUpdates)
						}}
					</Button>
				</div>
			</div>
		</template>
	</TabbedModal>
</template>

<style lang="scss" scoped>
.settings-search {
	min-height: 40px;
	min-width: 14rem;
	padding: 0 14px;
	border-radius: 12px;
	border: 1px solid var(--surface-5);
	background: var(--surface-3);
	color: var(--color-contrast);
	font: inherit;
	font-size: 14px;

	&:focus-visible {
		outline: 2px solid var(--color-brand);
		outline-offset: 1px;
	}
}

.app-settings-modal__footer {
	border-top: 1px solid var(--surface-5);
	margin-top: 0.75rem;
	padding-top: 0.75rem;
	background: transparent;
}
</style>
