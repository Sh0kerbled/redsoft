<template>
  <svg
    width="1200"
    height="565"
    viewBox="0 0 1200 565"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
  >
    <rect
      width="1200"
      height="565"
      rx="20"
      fill="url(#pattern-about)"
      fill-opacity="0.1"
    />
    <defs>
      <pattern
        id="pattern-about"
        patternContentUnits="objectBoundingBox"
        width="1"
        height="1"
      >
        <image
          :href="pattern"
          width="1620"
          height="1200"
          preserveAspectRatio="none"
          transform="matrix(0.000658249 0 0 0.00175409 -0.0139773 -0.0351517)"
        />
      </pattern>
    </defs>
  </svg>
</template>

<script setup>
import pattern from "./images/pattern.webp";
</script>
