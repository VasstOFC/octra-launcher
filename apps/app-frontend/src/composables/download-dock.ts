import type { PopupNotificationProgressItem } from '@lumen/ui'
import { ref } from 'vue'

/** Active downloads and installs, shown in the bottom dock instead of a corner toast. */
export const dockItems = ref<PopupNotificationProgressItem[]>([])
export const dockExpanded = ref(false)
