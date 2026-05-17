<template>
  <view class="dialogue-container">
    <!-- Messages list -->
    <scroll-view 
      id="dialogue-scroll"
      class="chat-scroll" 
      scroll-y="true" 
      :scroll-into-view="lastMsgId"
    >
      <view class="chat-wrapper">
        <view 
          class="message-row" 
          v-for="(msg, idx) in messages" 
          :key="idx"
          :id="'msg-' + idx"
          :class="msg.role"
        >
          <!-- User bubble -->
          <view class="bubble" v-if="msg.role === 'user'">
            <text class="bubble-text">{{ msg.content }}</text>
          </view>

          <!-- Assistant bubble -->
          <view class="bubble-assistant-wrapper" v-else>
            <view class="assistant-avatar">🤖</view>
            <view class="bubble">
              <text class="bubble-text">{{ msg.content }}</text>

              <!-- Display recommended recipes if available -->
              <view class="recipe-rec-box" v-if="msg.recommendations && msg.recommendations.length > 0">
                <view class="rec-title">{{ $t('dialogue.recTitle') }}</view>
                <view 
                  class="recipe-rec-item" 
                  v-for="rec in msg.recommendations" 
                  :key="rec.recipe_id"
                  @click="goToDetail(rec)"
                >
                  <image class="rec-img" :src="getRecipeImage(rec.recipe_name, rec.image_url)" mode="aspectFill"></image>
                  <view class="rec-info">
                    <text class="rec-name">{{ rec.recipe_name }}</text>
                    <text class="rec-meta" v-if="rec.cooking_time > 0">⏱ {{ rec.cooking_time }}分钟 | 🔥 {{ rec.difficulty_level }}</text>
                    <text class="rec-meta" v-else>⏱ — | 🔥 {{ rec.difficulty_level }}</text>
                  </view>
                </view>
              </view>

              <!-- Display suggested questions if any -->
              <view class="suggestions" v-if="msg.suggested_questions && msg.suggested_questions.length > 0">
                <template v-for="(q, sIdx) in msg.suggested_questions">
                  <!-- If quick replies found, show option buttons -->
                  <view v-if="getQuickReplies(q)" class="quick-reply-group" :key="'quick-' + sIdx">
                    <text class="quick-label">{{ q }}</text>
                    <view class="quick-options">
                      <view
                        class="quick-option-btn"
                        v-for="opt in getQuickReplies(q)"
                        :key="opt.text"
                        @click="sendSuggested(opt.text)"
                      >
                        {{ opt.display }}
                      </view>
                    </view>
                  </view>
                  <!-- Otherwise show fallback suggestion tag -->
                  <view v-else class="suggestion-tag" :key="'tag-' + sIdx" @click="sendSuggested(q)">{{ q }}</view>
                </template>
              </view>
            </view>
          </view>
        </view>
      </view>
    </scroll-view>

    <!-- Fixed Input area -->
    <view class="bottom-input-bar">
      <input
        class="chat-input"
        type="text"
        v-model="inputMsg"
        :placeholder="$t('dialogue.placeholder')"
        @confirm="sendMessage"
      />
      <button class="send-btn" @click="sendMessage">{{ $t('dialogue.btnSend') }}</button>
    </view>

    <!-- Fixed Bottom Tab Bar -->
    <view class="bottom-tab-bar">
      <view class="tab-item" @click="goToHome">
        <text class="icon">🏠</text>
        <text class="label">{{ $t('common.tab.home') }}</text>
      </view>
      <view class="tab-item" @click="goToHistory">
        <text class="icon">🕒</text>
        <text class="label">{{ $t('common.tab.history') }}</text>
      </view>
      <view class="tab-item tab-item-assistant active">
        <text class="icon">🤖</text>
        <text class="label">{{ $t('common.tab.assistant') }}</text>
      </view>
      <view class="tab-item" @click="goToShopping">
        <text class="icon">🛒</text>
        <text class="label">{{ $t('common.tab.shopping') }}</text>
      </view>
      <view class="tab-item" @click="goToProfile">
        <text class="icon">👨‍🍳</text>
        <text class="label">{{ $t('common.tab.profile') }}</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, nextTick, computed, watch } from 'vue';
import { onLoad, onShow } from '@dcloudio/uni-app';
import { useI18n } from 'vue-i18n';
import http from '../../utils/request';
import { getRecipeImage } from '../../utils/recipe-images';
import i18n from '../../i18n/index';

const { t } = useI18n();
const inputMsg = ref('');
const sessionId = ref('');
const lastMsgId = ref('');
const messages = ref([]);

// Fallback data for when i18n fails to load
const FALLBACK_WELCOME_MESSAGES = [
  '你好！我是你的 AI 厨房助手 🤖。我可以根据你的需求推荐合适的菜谱，帮助你快速找到灵感。告诉我你想吃什么，比如烹饪时间、就餐人数、口味偏好或菜系，我都可以为你定制！',
  '欢迎来到 AI 美食厨房 👨‍🍳！我是你的私人菜谱顾问，无论你是想快速解决晚餐，还是计划一场大餐，我都能帮你找到完美的菜谱。今天想吃点什么呢？',
  '嗨！👋 我是你的美食创意助手。冰箱里有什么食材吗？告诉我，我来帮你变出美味！或者你也可以告诉我你想吃的风格、难度或场景，我都可以推荐。'
];

const FALLBACK_SUGGESTED_QUESTIONS = [
  ['推荐快手菜', '适合减脂的菜', '适合两人的晚餐', '川菜有什么推荐', '清淡的家常菜', '适合宴客的大菜'],
  ['15分钟快手菜', '低脂低卡美食', '一个人吃什么好', '粤菜推荐', '素菜有什么推荐', '家庭聚餐大菜'],
  ['只用现有食材做菜', '健身餐推荐', '朋友聚餐吃什么', '浙菜有什么推荐', '开胃小菜', '办公室便当食谱']
];

// Build welcome messages dynamically from i18n
const welcomeMessages = computed(() => {
  const locale = i18n.global.locale.value;
  console.log('[Dialogue] Computing welcomeMessages, current locale:', locale);

  // Use getLocaleMessage API directly instead of t()
  const localeMessages = i18n.global.getLocaleMessage(locale);
  console.log('[Dialogue] getLocaleMessage result dialogue exists?', !!localeMessages?.dialogue);

  const msgs = localeMessages?.dialogue?.welcomeMessages;
  const questions = localeMessages?.dialogue?.suggestedQuestions;

  console.log('[Dialogue] msgs from getLocaleMessage:', msgs ? 'array' : 'missing');
  console.log('[Dialogue] questions from getLocaleMessage:', questions ? 'array' : 'missing');

  // Use fallback data if i18n fails
  const msgList = Array.isArray(msgs) ? msgs : FALLBACK_WELCOME_MESSAGES;
  const qList = Array.isArray(questions) ? questions : FALLBACK_SUGGESTED_QUESTIONS;

  console.log('[Dialogue] Using msgList from:', Array.isArray(msgs) ? 'i18n' : 'fallback');
  console.log('[Dialogue] msgList length:', msgList.length);

  if (!msgList || msgList.length === 0) {
    console.warn('No welcome messages available');
    return [];
  }

  return msgList.map((content, idx) => ({
    role: 'assistant',
    content,
    suggested_questions: qList[idx] || []
  }));
});

// Fallback quick replies data
const FALLBACK_QUICK_REPLIES = {
  cuisineOptions: [
    { text: '想吃川菜', display: '川菜' },
    { text: '想吃粤菜', display: '粤菜' },
    { text: '想吃浙菜', display: '浙菜' },
    { text: '想吃湘菜', display: '湘菜' },
    { text: '想吃素菜', display: '素菜' },
    { text: '不挑菜系', display: '随意' }
  ],
  servingsOptions: [
    { text: '一个人吃', display: '1人' },
    { text: '两个人吃', display: '2人' },
    { text: '三个人吃', display: '3人' },
    { text: '四个人以上', display: '4人+' }
  ],
  timeOptions: [
    { text: '希望15分钟内做好', display: '15分钟' },
    { text: '30分钟内做好就行', display: '30分钟' },
    { text: '1小时内做好', display: '1小时' },
    { text: '时间无所谓', display: '无所谓' }
  ],
  flavorOptions: [
    { text: '喜欢清淡口味', display: '清淡' },
    { text: '偏辣一点', display: '微辣' },
    { text: '很辣', display: '麻辣' },
    { text: '口味不挑', display: '不挑' }
  ]
};

// Build quick reply map - match question keywords to options
const QUICK_REPLY_MAP = computed(() => {
  const qr = t('dialogue.quickReplies');
  const quickReplies = (qr && typeof qr === 'object') ? qr : FALLBACK_QUICK_REPLIES;

  return {
    // Cuisine keyword patterns → cuisine options
    '菜系|什么菜|偏好.*菜|川菜|粤菜|浙菜|湘菜|素菜|家常菜': {
      options: quickReplies.cuisineOptions || FALLBACK_QUICK_REPLIES.cuisineOptions
    },
    // Servings keyword patterns → servings options
    '几个人|人数|多少人|一个人|两个人|三个人|四个人|朋友|聚餐|约会': {
      options: quickReplies.servingsOptions || FALLBACK_QUICK_REPLIES.servingsOptions
    },
    // Time keyword patterns → time options
    '多久|时间|要.*长|快手|分钟|小时|15|30|60': {
      options: quickReplies.timeOptions || FALLBACK_QUICK_REPLIES.timeOptions
    },
    // Flavor keyword patterns → flavor options
    '口味|清淡|辣|喜欢|微辣|麻辣|减脂|低脂|高蛋白|健身': {
      options: quickReplies.flavorOptions || FALLBACK_QUICK_REPLIES.flavorOptions
    }
  };
});

const getQuickReplies = (question) => {
  const map = QUICK_REPLY_MAP.value;
  for (const [pattern, data] of Object.entries(map)) {
    try {
      if (new RegExp(pattern).test(question)) {
        return data.options;
      }
    } catch (e) {
      console.warn('Invalid regex pattern:', pattern);
    }
  }
  return null;
};

// 调试函数：检查所有快捷回复映射是否正常
const debugQuickReplies = () => {
  const qr = t('dialogue.quickReplies');
  const quickReplies = (qr && typeof qr === 'object') ? qr : FALLBACK_QUICK_REPLIES;

  const allOptions = [
    ...quickReplies.cuisineOptions,
    ...quickReplies.servingsOptions,
    ...quickReplies.timeOptions,
    ...quickReplies.flavorOptions
  ];

  console.log('=== Quick Reply Mapping Debug ===');
  const mappingStatus = allOptions.map(opt => {
    const replies = getQuickReplies(opt.text);
    const status = replies ? '✅' : '❌';
    return {
      display: opt.display,
      text: opt.text,
      hasMapped: !!replies,
      status
    };
  });

  console.table(mappingStatus);

  const unmappedOptions = mappingStatus.filter(m => !m.hasMapped);
  if (unmappedOptions.length > 0) {
    console.error('❌ Unmapped options:', unmappedOptions.map(m => m.display));
  } else {
    console.log('✅ All options are mapped correctly!');
  }

  return mappingStatus;
};

const getRandomWelcome = () => {
  const msgs = welcomeMessages.value;
  console.log('[Dialogue] getRandomWelcome called, msgs.length:', msgs?.length);
  if (!msgs || msgs.length === 0) {
    console.warn('[Dialogue] getRandomWelcome: no messages available');
    return null;
  }
  const randomIdx = Math.floor(Math.random() * msgs.length);
  console.log('[Dialogue] getRandomWelcome selected index:', randomIdx);
  return msgs[randomIdx];
};

// Initialize welcome message when welcomeMessages are ready
const initializeWelcome = () => {
  console.log('[Dialogue] initializeWelcome called');
  const welcome = getRandomWelcome();
  if (welcome) {
    console.log('[Dialogue] Setting initial welcome message');
    messages.value = [welcome];
  } else {
    console.warn('[Dialogue] initializeWelcome: could not get welcome message');
  }
};

// Watch for welcome messages to be loaded
watch(
  () => welcomeMessages.value,
  (newVal) => {
    console.log('[Dialogue] WELCOME_MESSAGES WATCH triggered');
    console.log('[Dialogue] newVal length:', newVal?.length);
    console.log('[Dialogue] messages.value.length:', messages.value.length);
    if (newVal && newVal.length > 0 && messages.value.length === 0) {
      console.log('[Dialogue] Conditions met, calling initializeWelcome');
      initializeWelcome();
    } else {
      console.log('[Dialogue] Conditions not met for initializeWelcome');
    }
  },
  { immediate: true }
);

// Watch for language changes and update welcome message
watch(
  () => i18n.global.locale.value,
  (newLocale, oldLocale) => {
    console.log('[Dialogue] LOCALE WATCH TRIGGERED!');
    console.log('[Dialogue] Locale changed from', oldLocale, 'to', newLocale);
    console.log('[Dialogue] Current messages.value.length:', messages.value.length);
    console.log('[Dialogue] Current messages:', messages.value);
    console.log('[Dialogue] Current welcomeMessages.value:', welcomeMessages.value);

    // Clear and reinitialize welcome message when language changes
    const welcome = getRandomWelcome();
    console.log('[Dialogue] getRandomWelcome returned:', welcome);
    if (welcome) {
      messages.value = [welcome];
      console.log('[Dialogue] Welcome message updated to:', welcome.content.substring(0, 50) + '...');
    } else {
      console.warn('[Dialogue] getRandomWelcome returned null/undefined');
    }
  }
);

onLoad(() => {
  console.log('[Dialogue] onLoad triggered');
  uni.setNavigationBarTitle({ title: t('nav.dialogue') });
});

onShow(() => {
  console.log('[Dialogue] onShow triggered, messages.value.length:', messages.value.length);
  // Re-initialize if messages empty (language switched)
  if (messages.value.length === 0) {
    console.log('[Dialogue] Messages empty, calling initializeWelcome');
    initializeWelcome();
  }
  // Debug: Check quick reply mappings
  setTimeout(() => {
    debugQuickReplies();
  }, 500);
});

const sendSuggested = (q) => {
  inputMsg.value = q;
  sendMessage();
};

const sendMessage = async () => {
  const msg = inputMsg.value.trim();
  if (!msg) return;

  // Add message locally
  messages.value.push({ role: 'user', content: msg });
  inputMsg.value = '';

  // Trigger scroll to bottom
  scrollToBottom();

  try {
    console.log('[SendMessage] Sending request with message:', msg);
    const res = await http.post('/api/recommend/by-dialogue', {
      session_id: sessionId.value,
      message: msg
    });

    console.log('[SendMessage] Response received:', res);

    if (res.session_id) sessionId.value = res.session_id;

    console.log('[SendMessage] Adding assistant message with reply:', res.system_reply);
    messages.value.push({
      role: 'assistant',
      content: res.system_reply || t('dialogue.errorNoUnderstand'),
      suggested_questions: res.suggested_questions || [],
      recommendations: res.recommendations || []
    });

    scrollToBottom();
  } catch (err) {
    console.error('[SendMessage] Error occurred:', err);
    console.error('[SendMessage] Error type:', typeof err);
    console.error('[SendMessage] Error message:', err?.message);
    console.error('[SendMessage] Error details:', err);

    messages.value.push({
      role: 'assistant',
      content: t('dialogue.errorHelper')
    });
    scrollToBottom();
  }
};

const scrollToBottom = () => {
  nextTick(() => {
    setTimeout(() => {
      if (messages.value.length > 0) {
        lastMsgId.value = 'msg-' + (messages.value.length - 1);
      }
    }, 150); // Increased delay slightly to ensure DOM render in H5
  });
};

const goToDetail = (rec) => {
  const id = rec.recipe_id;
  const matchRate = rec.match_rate || 0;
  const url =
    rec.source === 'private'
      ? `/pages/private-recipe/detail?id=${id}&match_rate=${matchRate}`
      : `/pages/recipe/detail?id=${id}&match_rate=${matchRate}`;
  uni.navigateTo({ url });
};

const goToHome = () => {
  uni.navigateTo({ url: '/pages/index/index' });
};

const goToHistory = () => {
  uni.navigateTo({ url: '/pages/history/index' });
};

const goToShopping = () => {
  uni.navigateTo({ url: '/pages/shopping/index' });
};

const goToProfile = () => {
  uni.navigateTo({ url: '/pages/profile/profile' });
};
</script>

<style lang="scss" scoped>
.dialogue-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: #f7fafc;
}

.chat-scroll {
  flex: 1;
  overflow: hidden;

  .chat-wrapper {
    padding: 20px 16px 150px;

    .message-row {
      display: flex;
      margin-bottom: 24px;

      &.user {
        justify-content: flex-end;

        .bubble {
          background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
          color: #fff;
          border-top-right-radius: 4px;
        }
      }

      &.assistant {
        justify-content: flex-start;

        .bubble-assistant-wrapper {
          display: flex;
          align-items: flex-start;
          width: 88%;

          .assistant-avatar {
            font-size: 20px;
            margin-right: 8px;
            background-color: #ffffff;
            width: 36px;
            height: 36px;
            border-radius: 18px;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 4px 10px rgba(0,0,0,0.03);
            flex-shrink: 0;
          }

          .bubble {
            background-color: #ffffff;
            color: #2d3748;
            border-top-left-radius: 4px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.02);
            flex: 1;
          }
        }
      }

      .bubble {
        padding: 12px 16px;
        border-radius: 16px;
        max-width: 80%;
        line-height: 1.5;

        .bubble-text {
          font-size: 14px;
          word-break: break-all;
        }

        /* recipe recommendation UI */
        .recipe-rec-box {
          margin-top: 12px;
          border-top: 1px dashed #edf2f7;
          padding-top: 10px;

          .rec-title {
            font-size: 12px;
            font-weight: bold;
            color: #718096;
            margin-bottom: 8px;
          }

          .recipe-rec-item {
            display: flex;
            background-color: #fafbfc;
            border: 1px solid #edf2f7;
            border-radius: 8px;
            padding: 8px;
            margin-bottom: 8px;
            cursor: pointer;

            &:active {
              background-color: #edf2f7;
            }

            .rec-img {
              width: 50px;
              height: 50px;
              border-radius: 6px;
              margin-right: 10px;
            }

            .rec-info {
              display: flex;
              flex-direction: column;
              justify-content: space-around;

              .rec-name {
                font-size: 13px;
                font-weight: bold;
                color: #2d3748;
              }

              .rec-meta {
                font-size: 11px;
                color: #718096;
              }
            }
          }
        }

        /* suggested questions UI */
        .suggestions {
          display: flex;
          flex-wrap: wrap;
          gap: 6px 8px;
          margin-top: 12px;

          .suggestion-tag {
            font-size: 12px;
            color: $uni-color-primary;
            background-color: #fff1f0;
            border: 1px solid #ffa39e;
            padding: 6px 14px;
            border-radius: 14px;
            cursor: pointer;
            transition: all 0.2s ease;
            white-space: nowrap;

            &:active {
              background-color: #fff5f5;
              transform: scale(0.98);
            }
          }

          .quick-reply-group {
            width: 100%;
            margin-bottom: 8px;

            .quick-label {
              font-size: 12px;
              color: #718096;
              display: block;
              margin-bottom: 8px;
              font-weight: 500;
            }

            .quick-options {
              display: flex;
              flex-wrap: wrap;
              gap: 6px 8px;

              .quick-option-btn {
                font-size: 12px;
                color: #ffffff;
                background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
                padding: 6px 14px;
                border-radius: 14px;
                cursor: pointer;
                transition: all 0.2s ease;
                white-space: nowrap;

                &:active {
                  transform: scale(0.95);
                  opacity: 0.8;
                }
              }
            }
          }
        }
      }
    }
  }
}

.bottom-input-bar {
  position: fixed;
  bottom: 64px;
  left: 0;
  right: 0;
  background-color: #ffffff;
  padding: 12px 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  box-shadow: 0 -4px 15px rgba(0,0,0,0.02);
  z-index: 99;

  .chat-input {
    flex: 1;
    background-color: #f7fafc;
    border: 1px solid #edf2f7;
    border-radius: 20px;
    height: 40px;
    padding: 0 16px;
    font-size: 14px;
    color: #333;
  }

  .send-btn {
    height: 40px;
    line-height: 40px;
    background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
    color: #ffffff;
    font-size: 14px;
    font-weight: bold;
    border-radius: 20px;
    padding: 0 20px;
    border: none;
    box-shadow: 0 4px 12px rgba(255, 107, 107, 0.3);

    &:active {
      transform: scale(0.98);
    }
  }
}

.bottom-tab-bar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  height: 64px;
  background-color: #ffffff;
  display: flex;
  justify-content: space-around;
  align-items: center;
  box-shadow: 0 -4px 15px rgba(0, 0, 0, 0.05);
  border-top: 1px solid #f0f2f5;
  z-index: 100;
  padding-bottom: env(safe-area-inset-bottom);

  .tab-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    flex: 1;
    height: 100%;
    cursor: pointer;

    .icon {
      font-size: 20px;
      margin-bottom: 3px;
    }

    .label {
      font-size: 11px;
      color: #718096;
    }

    &.active {
      .label {
        color: $uni-color-primary;
        font-weight: bold;
      }
    }

    &.tab-item-assistant {
      position: relative;
      top: -12px;
      width: 58px;
      height: 58px;
      background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
      border-radius: 50%;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      box-shadow: 0 4px 12px rgba(255, 107, 107, 0.4);
      border: 3px solid #ffffff;
      z-index: 101;
      flex: none;
      transition: transform 0.2s;

      &:active {
        transform: scale(0.92);
      }

      .icon {
        font-size: 24px;
        margin-bottom: 0;
        color: #fff;
      }

      .label {
        font-size: 10px;
        color: #ffffff;
        font-weight: bold;
      }
    }
  }
}
</style>
