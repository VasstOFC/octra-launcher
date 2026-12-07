export type AccentId = 'malvo' | 'lawenda' | 'zielen' | 'blekit'

export interface AccentOption {
	id: AccentId
	/** Colours shown in the picker swatch: [action, highlight]. */
	swatch: [string, string]
}

export const ACCENTS: AccentOption[] = [
	{ id: 'malvo', swatch: ['#1f6149', '#b4a0ea'] },
	{ id: 'lawenda', swatch: ['#5b4a99', '#c3b5f0'] },
	{ id: 'zielen', swatch: ['#1f6149', '#7fd1ac'] },
	{ id: 'blekit', swatch: ['#1d4ed8', '#8db8ff'] },
]

const STORAGE_KEY = 'malvo.accent'

export function getAccent(): AccentId {
	try {
		const stored = localStorage.getItem(STORAGE_KEY)
		if (ACCENTS.some((accent) => accent.id === stored)) return stored as AccentId
	} catch {
		// storage unavailable
	}
	return 'malvo'
}

export function applyAccent(id: AccentId): void {
	const root = document.documentElement
	if (id === 'malvo') {
		root.removeAttribute('data-accent')
	} else {
		root.setAttribute('data-accent', id)
	}
}

export function setAccent(id: AccentId): void {
	try {
		localStorage.setItem(STORAGE_KEY, id)
	} catch {
		// the choice just will not persist
	}
	applyAccent(id)
}
