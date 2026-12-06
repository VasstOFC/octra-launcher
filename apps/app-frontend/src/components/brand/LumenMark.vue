<template>
	<svg
		viewBox="0 0 26 26"
		fill="none"
		stroke="currentColor"
		stroke-width="1.6"
		stroke-linejoin="round"
		aria-hidden="true"
		class="malvo-mark"
		:class="{ 'malvo-mark--animate': animate }"
	>
		<path d="M13 2 23 8v10l-10 6L3 18V8z" />
		<path d="M3 8l10 6 10-6M13 14v10" />
	</svg>
</template>

<script setup lang="ts">
defineProps({
	animate: {
		type: Boolean,
		default: false,
	},
})
</script>

<style scoped>
.malvo-mark {
	display: block;
	color: #c3b5f0;
	user-select: none;
}

.malvo-mark--animate {
	animation: malvo-settle 0.9s cubic-bezier(0.32, 0.72, 0, 1) both;
}

@keyframes malvo-settle {
	0% {
		opacity: 0;
		transform: scale(0.9) translateY(0.35rem);
	}
	100% {
		opacity: 1;
		transform: scale(1) translateY(0);
	}
}

@media (prefers-reduced-motion: reduce) {
	.malvo-mark--animate {
		animation: none;
		opacity: 1;
		transform: none;
	}
}
</style>
