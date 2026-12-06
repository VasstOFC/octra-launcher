import { getVersion } from '@tauri-apps/api/app'

export type UpdateChannel = 'stable' | 'insider'

const STORAGE_KEY = 'malvo.updateChannel'

/** Builds installed from the dev channel carry a "-dev.N" version and default to Insider. */
export async function getUpdateChannel(): Promise<UpdateChannel> {
	try {
		const stored = localStorage.getItem(STORAGE_KEY)
		if (stored === 'stable' || stored === 'insider') return stored
	} catch {
		// storage unavailable, fall through to the default
	}
	try {
		return (await getVersion()).includes('-dev') ? 'insider' : 'stable'
	} catch {
		return 'stable'
	}
}

export function setUpdateChannel(channel: UpdateChannel): void {
	try {
		localStorage.setItem(STORAGE_KEY, channel)
	} catch {
		// ignore, the choice just will not persist
	}
}
