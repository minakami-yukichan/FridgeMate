import { createSSRApp } from 'vue';
import { createPinia } from 'pinia';
import piniaPluginPersistedstate from 'pinia-plugin-persistedstate';
import i18n from './i18n/index';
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

  // app.use(uvUI);

  return {
    app,
    pinia
  };
}
