<template>
  <div class="flex min-h-screen flex-col bg-black font-sans text-white">
    <Navbar class="sticky top-0 z-50" />

    <main class="flex flex-1 items-center justify-center px-4 py-10 sm:px-6 sm:py-16">
      <AuthCard />
    </main>

    <Footer />
  </div>
</template>

<script setup>
import Navbar from "@/components/Navbar.vue";
import Footer from "@/components/Footer.vue";
import AuthCard from "@/components/authComponents/AuthCard.vue";
</script>
