<template>
  <view class="dialogue-container">
    <!-- Messages list -->
    <scroll-view 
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
                <view class="rec-title">为您量身推荐：</view>
                <view 
                  class="recipe-rec-item" 
                  v-for="rec in msg.recommendations" 
                  :key="rec.recipe_id"
                  @click="goToDetail(rec)"
                >
                  <image class="rec-img" :src="rec.image_url || defaultImg" mode="aspectFill"></image>
                  <view class="rec-info">
                    <text class="rec-name">{{ rec.recipe_name }}</text>
                    <text class="rec-meta" v-if="rec.cooking_time > 0">⏱ {{ rec.cooking_time }}分钟 | 🔥 {{ rec.difficulty_level }}</text>
                    <text class="rec-meta" v-else>⏱ — | 🔥 {{ rec.difficulty_level }}</text>
                  </view>
                </view>
              </view>

              <!-- Display suggested questions if any -->
              <view class="suggestions" v-if="msg.suggested_questions && msg.suggested_questions.length > 0">
                <view 
                  class="suggestion-tag" 
                  v-for="(q, sIdx) in msg.suggested_questions" 
                  :key="sIdx"
                  @click="sendSuggested(q)"
                >
                  {{ q }}
                </view>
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
        placeholder="说说你想吃点什么，或者有什么需求？" 
        @confirm="sendMessage"
      />
      <button class="send-btn" @click="sendMessage">发送</button>
    </view>

    <!-- Fixed Bottom Tab Bar -->
    <view class="bottom-tab-bar">
      <view class="tab-item" @click="goToHome">
        <text class="icon">🏠</text>
        <text class="label">首页</text>
      </view>
      <view class="tab-item" @click="goToHistory">
        <text class="icon">🕒</text>
        <text class="label">历史</text>
      </view>
      <view class="tab-item tab-item-assistant active">
        <text class="icon">🤖</text>
        <text class="label">助手</text>
      </view>
      <view class="tab-item" @click="goToShopping">
        <text class="icon">🛒</text>
        <text class="label">清单</text>
      </view>
      <view class="tab-item" @click="goToProfile">
        <text class="icon">👨‍🍳</text>
        <text class="label">个人</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue';
import http from '../../utils/request';

const inputMsg = ref('');
const sessionId = ref('');
const lastMsgId = ref('');
const defaultImg = 'https://images.unsplash.com/photo-1498837167339-4705a201c107?q=80&w=500&auto=format&fit=crop';

const messages = ref([
  {
    role: 'assistant',
    content: '你好呀！我是您的 AI 厨房助手。告诉我你想吃什么（比如：几个人吃，想吃什么口味，或希望做菜时长限制），我会为您定制食谱！',
    suggested_questions: ['推荐快手菜', '来点开胃菜', '适合两人的美食']
  }
]);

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
    const res = await http.post('/api/recommend/by-dialogue', {
      session_id: sessionId.value,
      message: msg
    });

    if (res.session_id) sessionId.value = res.session_id;

    messages.value.push({
      role: 'assistant',
      content: res.system_reply || '对不起，我暂时没有理解，您可以尝试重新描述一下。',
      suggested_questions: res.suggested_questions || [],
      recommendations: res.recommendations || []
    });

    scrollToBottom();
  } catch (err) {
    console.error('Dialogue failed', err);
    messages.value.push({
      role: 'assistant',
      content: '对不起，小助手暂时开小差了。请稍后再试。'
    });
    scrollToBottom();
  }
};

const scrollToBottom = () => {
  setTimeout(() => {
    lastMsgId.value = 'msg-' + (messages.value.length - 1);
  }, 100);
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
  uni.reLaunch({ url: '/pages/index/index' });
};

const goToHistory = () => {
  uni.reLaunch({ url: '/pages/history/index' });
};

const goToShopping = () => {
  uni.reLaunch({ url: '/pages/shopping/index' });
};

const goToProfile = () => {
  uni.reLaunch({ url: '/pages/profile/profile' });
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
          gap: 8px;
          margin-top: 12px;

          .suggestion-tag {
            font-size: 11px;
            color: $uni-color-primary;
            background-color: #fff1f0;
            border: 1px solid #ffa39e;
            padding: 4px 12px;
            border-radius: 12px;
            cursor: pointer;

            &:active {
              background-color: #fff5f5;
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
