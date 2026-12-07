<script setup lang="ts">
import { Button, defineMessages, injectNotificationManager, useVIntl } from '@lumen/ui'
import { getVersion } from '@tauri-apps/api/app'
import { platform as getOsPlatform, version as getOsVersion } from '@tauri-apps/plugin-os'
import { onMounted, ref } from 'vue'

import { SettingsGroup, SettingsRow } from '@/components/ui/settings/_shared'
import {
	appUpdateState,
	checkForAppUpdatesManually,
	downloadAvailableAppUpdate,
	openAppUpdateChangelog,
} from '@/providers/app-update.ts'
import { getUpdateChannel, setUpdateChannel, type UpdateChannel } from '@/helpers/update-channel'
import { copyToClipboard, showAppDbBackupsFolder, showLauncherLogsFolder } from '@/helpers/utils'

const { formatMessage } = useVIntl()
const { handleError, addNotification } = injectNotificationManager()
const { availableUpdate } = appUpdateState

const messages = defineMessages({
	channelGroup: { id: 'app.settings.updates.channel.group', defaultMessage: 'Update channel' },
	channelTitle: { id: 'app.settings.updates.channel.title', defaultMessage: 'Channel' },
	channelDescription: {
		id: 'app.settings.updates.channel.description',
		defaultMessage:
			'Stable gets tested releases. Insider gets every new build first, but may be unfinished or unstable. Switching never downgrades the app.',
	},
	stable: { id: 'app.settings.updates.channel.stable', defaultMessage: 'Stable' },
	insider: { id: 'app.settings.updates.channel.insider', defaultMessage: 'Insider' },
	versionGroup: { id: 'app.settings.updates.version.group', defaultMessage: 'Version' },
	versionTitle: { id: 'app.settings.updates.version.title', defaultMessage: 'Malvo App {version}' },
	lastChecked: {
		id: 'app.settings.updates.version.last-checked',
		defaultMessage: 'Last checked: {time}',
	},
	neverChecked: {
		id: 'app.settings.updates.version.never-checked',
		defaultMessage: 'Not checked in this session. The app checks every 5 minutes.',
	},
	check: { id: 'app.settings.updates.check', defaultMessage: 'Check for updates' },
	checking: { id: 'app.settings.updates.checking', defaultMessage: 'Checking…' },
	latest: { id: 'app.settings.updates.latest', defaultMessage: 'You are on the latest version.' },
	available: {
		id: 'app.settings.updates.available',
		defaultMessage: 'Version {version} is available',
	},
	install: { id: 'app.settings.updates.install', defaultMessage: 'Update' },
	changelog: { id: 'app.settings.updates.changelog', defaultMessage: "What's new" },
	discordGroup: { id: 'app.settings.updates.discord.group', defaultMessage: 'Discord status' },
	discordTitle: { id: 'app.settings.updates.discord.title', defaultMessage: 'How your status looks' },
	discordDescription: {
		id: 'app.settings.updates.discord.description',
		defaultMessage: 'You can turn it on or off under Behavior.',
	},
	discordPlaying: { id: 'app.settings.updates.discord.playing', defaultMessage: 'Playing: My instance' },
	discordMenu: { id: 'app.settings.updates.discord.menu', defaultMessage: 'In the menu' },
	dataGroup: { id: 'app.settings.updates.data.group', defaultMessage: 'Help and data' },
	openLogs: { id: 'app.settings.updates.data.logs', defaultMessage: 'Open logs folder' },
	openLogsDescription: {
		id: 'app.settings.updates.data.logs-description',
		defaultMessage: 'Attach the newest file when reporting a bug.',
	},
	openBackups: { id: 'app.settings.updates.data.backups', defaultMessage: 'Open backups folder' },
	openBackupsDescription: {
		id: 'app.settings.updates.data.backups-description',
		defaultMessage: 'Automatic copies of the app database.',
	},
	copyDiagnostics: { id: 'app.settings.updates.data.copy', defaultMessage: 'Copy diagnostics' },
	copyDiagnosticsDescription: {
		id: 'app.settings.updates.data.copy-description',
		defaultMessage: 'Version, channel and system, ready to paste into a report.',
	},
	open: { id: 'app.settings.updates.open', defaultMessage: 'Open' },
	copy: { id: 'app.settings.updates.copy', defaultMessage: 'Copy' },
	copied: { id: 'app.settings.updates.copied', defaultMessage: 'Copied' },
	checkFailed: {
		id: 'app.settings.updates.check-failed',
		defaultMessage: 'Could not check for updates. Try again later.',
	},
})

const version = ref('')
const osLabel = ref('')
const channel = ref<UpdateChannel>('stable')
const checking = ref(false)
const lastChecked = ref<Date | null>(null)
const upToDate = ref(false)

onMounted(async () => {
	version.value = await getVersion().catch(() => '')
	osLabel.value = `${getOsPlatform()} ${getOsVersion()}`
	channel.value = await getUpdateChannel()
})

function onChannelChange(event: Event) {
	const value: UpdateChannel =
		(event.target as HTMLSelectElement).value === 'insider' ? 'insider' : 'stable'
	channel.value = value
	setUpdateChannel(value)
	void check()
}

async function check() {
	if (checking.value) return
	checking.value = true
	upToDate.value = false
	try {
		const result = await checkForAppUpdatesManually()
		lastChecked.value = new Date()
		if (result === 'latest') upToDate.value = true
		if (result === 'error') handleError(formatMessage(messages.checkFailed))
	} catch (error) {
		handleError(error as Error)
	} finally {
		checking.value = false
	}
}

async function update() {
	try {
		await downloadAvailableAppUpdate()
	} catch (error) {
		handleError(error as Error)
	}
}

async function run(action: () => Promise<unknown>) {
	try {
		await action()
	} catch (error) {
		handleError(error as Error)
	}
}

async function copyDiagnostics() {
	const lines = [
		`Malvo App ${version.value}`,
		`Channel: ${channel.value}`,
		`System: ${osLabel.value}`,
		`Locale: ${navigator.language}`,
	]
	await run(() => copyToClipboard(lines.join('\n')))
	addNotification({ type: 'success', title: formatMessage(messages.copyDiagnostics), text: formatMessage(messages.copied) })
}
</script>

<template>
	<div class="flex flex-col gap-2">
		<SettingsGroup :label="formatMessage(messages.channelGroup)">
			<SettingsRow
				control-id="update-channel-select"
				:title="formatMessage(messages.channelTitle)"
				:description="formatMessage(messages.channelDescription)"
			>
				<template #default="{ controlId }">
					<select
						:id="controlId"
						:value="channel"
						class="min-h-[40px] rounded-xl border border-solid border-surface-5 bg-surface-3 px-3 text-primary"
						@change="onChannelChange"
					>
						<option value="stable">{{ formatMessage(messages.stable) }}</option>
						<option value="insider">{{ formatMessage(messages.insider) }}</option>
					</select>
				</template>
			</SettingsRow>
		</SettingsGroup>

		<SettingsGroup :label="formatMessage(messages.versionGroup)">
			<SettingsRow
				control-id="app-version"
				:title="formatMessage(messages.versionTitle, { version })"
				:description="
					upToDate
						? formatMessage(messages.latest)
						: lastChecked
							? formatMessage(messages.lastChecked, { time: lastChecked.toLocaleTimeString() })
							: formatMessage(messages.neverChecked)
				"
			>
				<Button :disabled="checking" @click="check">
					{{ checking ? formatMessage(messages.checking) : formatMessage(messages.check) }}
				</Button>
			</SettingsRow>
			<SettingsRow
				v-if="availableUpdate"
				control-id="app-update-available"
				:title="formatMessage(messages.available, { version: availableUpdate.version })"
			>
				<div class="flex gap-2">
					<Button type="outlined" @click="run(openAppUpdateChangelog)">
						{{ formatMessage(messages.changelog) }}
					</Button>
					<Button type="colored" color="brand" @click="update">
						{{ formatMessage(messages.install) }}
					</Button>
				</div>
			</SettingsRow>
		</SettingsGroup>

		<SettingsGroup :label="formatMessage(messages.discordGroup)">
			<SettingsRow
				control-id="discord-preview"
				:title="formatMessage(messages.discordTitle)"
				:description="formatMessage(messages.discordDescription)"
			>
				<div class="discord-preview" aria-hidden="true">
					<strong>{{ formatMessage(messages.discordPlaying) }}</strong>
					<span>Malvo App</span>
				</div>
			</SettingsRow>
		</SettingsGroup>

		<SettingsGroup :label="formatMessage(messages.dataGroup)">
			<SettingsRow
				control-id="open-logs"
				:title="formatMessage(messages.openLogs)"
				:description="formatMessage(messages.openLogsDescription)"
			>
				<Button type="outlined" @click="run(showLauncherLogsFolder)">
					{{ formatMessage(messages.open) }}
				</Button>
			</SettingsRow>
			<SettingsRow
				control-id="open-backups"
				:title="formatMessage(messages.openBackups)"
				:description="formatMessage(messages.openBackupsDescription)"
			>
				<Button type="outlined" @click="run(showAppDbBackupsFolder)">
					{{ formatMessage(messages.open) }}
				</Button>
			</SettingsRow>
			<SettingsRow
				control-id="copy-diagnostics"
				:title="formatMessage(messages.copyDiagnostics)"
				:description="formatMessage(messages.copyDiagnosticsDescription)"
			>
				<Button type="outlined" @click="copyDiagnostics">
					{{ formatMessage(messages.copy) }}
				</Button>
			</SettingsRow>
		</SettingsGroup>
	</div>
</template>

<style scoped lang="scss">
.discord-preview {
	display: flex;
	flex-direction: column;
	gap: 2px;
	min-width: 190px;
	padding: 10px 14px;
	border-radius: 12px;
	background: var(--surface-3);
	border: 1px solid var(--surface-5);
	font-size: 12px;
	color: var(--color-secondary);

	strong {
		font-size: 13px;
		color: var(--color-contrast);
	}
}
</style>
