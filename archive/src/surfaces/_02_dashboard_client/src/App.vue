<!--
Purpose: Client application root component that manages basic layout.
Problem: A global container is needed for top-level error handling, toast notifications, and basic styling.
Solution: Main component wrapper with Toaster integration for instant feedback and error capture system (onErrorCaptured).
-->
<script setup lang="ts">
import { onErrorCaptured } from 'vue';
import { Toaster, toast } from 'vue-sonner';

onErrorCaptured((err) => {
  console.error("Captured Component Error:", err);
  toast.error("Application Error: " + err);
  return false;
});
</script>

<template>
  <div class="h-screen w-screen overflow-hidden bg-[#1a1a1a]">
    <Toaster richColors />
    <RouterView />
  </div>
</template>

<style>
@import './styles/index.css';

html,
body {
  margin: 0;
  padding: 0;
  overflow: hidden;
}
</style>
