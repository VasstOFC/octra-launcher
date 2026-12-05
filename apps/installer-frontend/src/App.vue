<script setup lang="ts">
import { computed } from 'vue'

import ProgressBar from '@/components/ProgressBar.vue'
import { useInstaller } from '@/composables/use-installer'

const {
	step,
	mode,
	installDir,
	desktopShortcut,
	launchAfter,
	progress,
	statusMessage,
	error,
	installing,
	browseInstallDir,
	startInstall,
	startUninstall,
	closeInstaller,
} = useInstaller()

const isUninstall = computed(() => mode.value?.mode === 'uninstall')
const busy = computed(() => ['progress', 'updating', 'uninstalling'].includes(step.value))
</script>

<template>
	<div class="shell" :class="{ 'shell--uninstall': isUninstall }">
		<aside class="art" data-tauri-drag-region>
			<span v-if="!isUninstall" class="art__moon" />
			<span class="art__hill" />
			<span class="art__front" />
			<span class="art__name">Malvo App</span>
		</aside>

		<main class="panel">
			<div class="panel__top" data-tauri-drag-region>
				<button
					type="button"
					class="close"
					aria-label="Zamknij"
					:disabled="busy"
					@click="closeInstaller"
				>
					<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true">
						<path d="M1 1l10 10M11 1L1 11" stroke="currentColor" stroke-width="1.5" />
					</svg>
				</button>
			</div>

			<template v-if="step === 'welcome' || step === 'destination' || step === 'options'">
				<div class="body">
					<h1>Zainstaluj Malvo App</h1>
					<label class="field" for="install-dir">Folder instalacji</label>
					<div class="field__row">
						<input id="install-dir" v-model="installDir" type="text" spellcheck="false" />
						<button type="button" class="btn btn--secondary" @click="browseInstallDir">
							Zmień
						</button>
					</div>
					<label class="option">
						<input v-model="desktopShortcut" type="checkbox" />
						Utwórz skrót na pulpicie
					</label>
					<label class="option">
						<input v-model="launchAfter" type="checkbox" />
						Uruchom po instalacji
					</label>
					<p v-if="error" class="error" role="alert">{{ error }}</p>
				</div>
				<button
					type="button"
					class="btn btn--primary"
					:disabled="installing || !installDir"
					@click="startInstall"
				>
					Zainstaluj
				</button>
			</template>

			<div v-else-if="step === 'progress' || step === 'updating'" class="body body--center">
				<h1>{{ step === 'updating' ? 'Aktualizowanie' : 'Instalowanie' }}</h1>
				<ProgressBar :progress="progress" />
				<p class="muted" aria-live="polite">{{ statusMessage }} {{ progress }}%</p>
			</div>

			<template v-else-if="step === 'done'">
				<div class="body body--center">
					<h1>Gotowe</h1>
					<p class="muted">Malvo App został zainstalowany w {{ installDir }}</p>
				</div>
				<button type="button" class="btn btn--primary" @click="closeInstaller">Zamknij</button>
			</template>

			<div v-else-if="step === 'updated'" class="body body--center">
				<h1>Zaktualizowano</h1>
				<p class="muted">Uruchamiamy Malvo App.</p>
			</div>

			<template v-else-if="step === 'update-error'">
				<div class="body body--center">
					<h1>Aktualizacja nie powiodła się</h1>
					<p class="error" role="alert">{{ error }}</p>
				</div>
				<button type="button" class="btn btn--secondary" @click="closeInstaller">Zamknij</button>
			</template>

			<template v-else-if="step === 'uninstall'">
				<div class="body">
					<h1>Odinstaluj Malvo App</h1>
					<p class="muted">Usuniemy program i skróty z folderu {{ installDir }}</p>
					<p class="muted">Światy, instancje, ustawienia i skiny zostaną na dysku.</p>
					<p v-if="error" class="error" role="alert">{{ error }}</p>
				</div>
				<button type="button" class="btn btn--danger" @click="startUninstall">Odinstaluj</button>
			</template>

			<div v-else-if="step === 'uninstalling'" class="body body--center">
				<h1>Odinstalowywanie</h1>
				<p class="muted">Usuwanie plików programu.</p>
			</div>

			<template v-else>
				<div class="body body--center">
					<h1>Odinstalowano</h1>
					<p class="muted">Dane gry pozostały na dysku.</p>
				</div>
				<button type="button" class="btn btn--secondary" @click="closeInstaller">Zamknij</button>
			</template>
		</main>
	</div>
</template>
