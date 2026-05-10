<script setup>
import { onLaunch, onShow, onHide } from '@dcloudio/uni-app';
import { nextTick } from 'vue';
import { useI18n } from 'vue-i18n';
import { useUserStore } from './store/user';
import i18n from './i18n/index';
import zh from './locales/zh';
import en from './locales/en';

const userStore = useUserStore();

onLaunch(async () => {
  // Ensure messages are loaded
  if (!i18n.global.getLocaleMessage('en').dialogue) {
    console.log('[App] Re-setting messages...');
    i18n.global.setLocaleMessage('zh', zh);
    i18n.global.setLocaleMessage('en', en);
    await nextTick();
  }

  // Initialize language from user store
  const savedLang = userStore.language || 'zh';
  i18n.global.locale.value = savedLang;
  console.log('App Launch - Language set to:', savedLang);
});
onShow(() => {
  console.log('App Show');
});
onHide(() => {
  console.log('App Hide');
});
</script>

<style lang="scss">
/* 引入 uv-ui 核心 css (如果安装了的话) */
/* @import 'uv-ui/index.scss'; */

/* 全局样式 */
page {
  background-color: #f5f6f8;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
}
</style>
