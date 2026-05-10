<script setup>
import { onLaunch, onShow, onHide } from '@dcloudio/uni-app';
import { useI18n } from 'vue-i18n';
import { useUserStore } from './store/user';

const { locale } = useI18n();
const userStore = useUserStore();

onLaunch(() => {
  // Initialize language from user store
  const savedLang = userStore.language || 'zh';
  locale.value = savedLang;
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
