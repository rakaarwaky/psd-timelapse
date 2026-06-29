<script setup lang="ts">
/**
 * LoginPage — Authentication Page
 * ================================
 * Tujuan: Halaman login/register untuk Dashboard Engine.
 * Masalah: Backend auth sudah ada tapi tidak ada UI.
 * Solusi: Login/register form dengan JWT token handling.
 */
import { ref, computed } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import { NForm, NFormItem, NInput, NButton, NText, NIcon, NAlert } from 'naive-ui';
import { LayersOutline, LockClosedOutline, PersonOutline, MailOutline } from '@vicons/ionicons5';
import { useAuthStore } from '@/stores/authStore';

const router = useRouter();
const route = useRoute();
const authStore = useAuthStore();

const isRegister = ref(false);
const form = ref({
  username: '',
  email: '',
  password: '',
});

const isValid = computed(() => {
  if (!form.value.username || !form.value.password) return false;
  if (isRegister.value && !form.value.email) return false;
  return true;
});

async function handleSubmit() {
  if (!isValid.value) return;
  try {
    if (isRegister.value) {
      await authStore.register({
        username: form.value.username,
        email: form.value.email,
        password: form.value.password,
      });
    } else {
      await authStore.login({
        username: form.value.username,
        password: form.value.password,
      });
    }
    const redirect = (route.query.redirect as string) || '/dashboard';
    router.push(redirect);
  } catch {
    // Error already set in authStore
  }
}
</script>

<template>
  <div class="min-h-screen w-full flex items-center justify-center bg-[#0a0c10] p-4">
    <!-- Background glow effects -->
    <div class="fixed inset-0 overflow-hidden pointer-events-none">
      <div class="absolute top-1/4 left-1/4 w-96 h-96 bg-indigo-500/5 rounded-full blur-3xl"></div>
      <div class="absolute bottom-1/4 right-1/4 w-96 h-96 bg-cyan-500/5 rounded-full blur-3xl"></div>
    </div>

    <div class="w-full max-w-md relative z-10">
      <!-- Brand -->
      <div class="text-center mb-8">
        <div class="flex items-center justify-center gap-3 mb-3">
          <n-icon size="32" class="text-indigo-400"><LayersOutline /></n-icon>
          <span class="font-extrabold text-2xl text-transparent bg-clip-text bg-linear-to-r from-indigo-400 to-cyan-400 tracking-wide">PSD TIMELAPSE</span>
        </div>
        <p class="text-sm text-slate-500">Agentic Engineering System — Dashboard</p>
      </div>

      <!-- Login Card -->
      <div class="bg-[#12141c] border border-[#1e2030] rounded-2xl p-8 shadow-2xl shadow-indigo-500/5">
        <h2 class="text-lg font-bold text-slate-100 mb-6">
          {{ isRegister ? 'Buat Akun Baru' : 'Masuk ke Dashboard' }}
        </h2>

        <n-alert v-if="authStore.error" type="error" :bordered="false" class="mb-4" closable>
          {{ authStore.error }}
        </n-alert>

        <n-form label-placement="top" size="large">
          <n-form-item label="Username">
            <n-input
              v-model:value="form.username"
              placeholder="Masukkan username"
              @keydown.enter="handleSubmit"
            >
              <template #prefix>
                <n-icon :component="PersonOutline" class="text-slate-500" />
              </template>
            </n-input>
          </n-form-item>

          <n-form-item v-if="isRegister" label="Email">
            <n-input
              v-model:value="form.email"
              placeholder="email@example.com"
              @keydown.enter="handleSubmit"
            >
              <template #prefix>
                <n-icon :component="MailOutline" class="text-slate-500" />
              </template>
            </n-input>
          </n-form-item>

          <n-form-item label="Password">
            <n-input
              v-model:value="form.password"
              type="password"
              show-password-on="click"
              placeholder="Masukkan password"
              @keydown.enter="handleSubmit"
            >
              <template #prefix>
                <n-icon :component="LockClosedOutline" class="text-slate-500" />
              </template>
            </n-input>
          </n-form-item>

          <n-button
            type="primary"
            block
            size="large"
            :loading="authStore.loading"
            :disabled="!isValid"
            @click="handleSubmit"
            class="mt-2"
          >
            {{ isRegister ? '🚀 Daftar' : '🔑 Masuk' }}
          </n-button>
        </n-form>

        <div class="mt-6 text-center">
          <n-text depth="3" class="text-sm">
            {{ isRegister ? 'Sudah punya akun?' : 'Belum punya akun?' }}
            <button
              @click="isRegister = !isRegister; authStore.error = null"
              class="text-indigo-400 hover:text-indigo-300 font-semibold ml-1 transition-colors"
            >
              {{ isRegister ? 'Masuk' : 'Daftar' }}
            </button>
          </n-text>
        </div>
      </div>

      <!-- Footer -->
      <div class="text-center mt-6 text-[10px] text-slate-600 font-mono">
        PsdTimelapse AES Engine v1.0.0
      </div>
    </div>
  </div>
</template>
