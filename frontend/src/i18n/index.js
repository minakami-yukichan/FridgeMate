import { createI18n } from 'vue-i18n'
import zh from '../locales/zh'
import en from '../locales/en'

// Create with empty messages, then populate immediately
const i18n = createI18n({
  legacy: false,
  locale: 'zh',
  fallbackLocale: 'zh',
  messages: {},
  globalInjection: true,
  missingWarn: false,
  fallbackWarn: false
})

// Set messages directly right after creation
i18n.global.setLocaleMessage('zh', zh)
i18n.global.setLocaleMessage('en', en)

console.log('[I18n] Messages initialized');
console.log('[I18n] zh dialogue exists:', !!i18n.global.getLocaleMessage('zh')?.dialogue);
console.log('[I18n] en dialogue exists:', !!i18n.global.getLocaleMessage('en')?.dialogue);

export default i18n
export const { t } = i18n.global
