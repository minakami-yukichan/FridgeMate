import { createSSRApp } from 'vue';
import { createPinia } from 'pinia';
import piniaPluginPersistedstate from 'pinia-plugin-persistedstate';
import i18n from './i18n/index';
import zh from './locales/zh';
import en from './locales/en';
import App from './App.vue';

// 如果通过 npm 完整安装 uv-ui，可以在此引入
// import uvUI from 'uv-ui';

export function createApp() {
  const app = createSSRApp(App);

  // Setup Pinia
  const pinia = createPinia();
  pinia.use(piniaPluginPersistedstate);
  app.use(pinia);

  // Setup i18n
  app.use(i18n);

  // Ensure messages are properly set
  console.log('[Main] Setting locale messages...');
  console.log('[Main] zh object keys:', Object.keys(zh));
  console.log('[Main] en object keys:', Object.keys(en));
  console.log('[Main] zh.dialogue exists?', !!zh.dialogue);
  console.log('[Main] en.dialogue exists?', !!en.dialogue);

  i18n.global.setLocaleMessage('zh', zh);
  i18n.global.setLocaleMessage('en', en);
  console.log('[Main] Locale messages set');
  console.log('[Main] i18n.global.messages:', i18n.global.messages);
  if (i18n.global.messages?.value) {
    console.log('[Main] i18n.global.messages.value.en:', i18n.global.messages.value.en);
  }

  // Try getting a locale message
  const testZh = i18n.global.getLocaleMessage('zh');
  const testEn = i18n.global.getLocaleMessage('en');
  console.log('[Main] getLocaleMessage(zh) dialogue:', testZh?.dialogue ? 'exists' : 'missing');
  console.log('[Main] getLocaleMessage(en) dialogue:', testEn?.dialogue ? 'exists' : 'missing');

  // app.use(uvUI);

  return {
    app,
    pinia
  };
}
