<template>
	<div class="progress-bar">
		<div class="progress-bar__fill" :style="{ width: `${progress}%` }" />
	</div>
</template>

<script setup lang="ts">
defineProps<{ progress: number }>()
</script>

<style scoped>
.progress-bar {
	width: 100%;
	height: 0.5rem;
	background-color: #34363e;
	border-radius: 4px;
	overflow: hidden;
}

.progress-bar__fill {
	height: 100%;
	background: linear-gradient(90deg, #3d6bf0, #9c86e0 55%, #e0d4f7);
	transition: width 0.25s ease-out;
}
</style>
