<template>
  <svg
    width="1080"
    height="608"
    viewBox="0 0 1080 608"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
  >
    <image
      :href="heroDashboard"
      width="1080"
      height="608"
      preserveAspectRatio="xMidYMid slice"
      fetchpriority="high"
    />
  </svg>
</template>

<script setup>
import heroDashboard from "./images/hero-dashboard.webp";
</script>
