<template>
  <view class="history-container">
    <view v-if="loading && recordList.length === 0" class="loading-state">
      <text>{{ $t('history.loadingTitle') }}</text>
    </view>

    <scroll-view v-else class="list-scroll" scroll-y="true" @scrolltolower="loadMore">
      <view class="list-wrapper">
        <view class="empty-state" v-if="!loading && recordList.length === 0">
          <text>{{ $t('history.emptyState') }}</text>
        </view>

        <!-- Timeline of cooking records -->
        <view class="timeline-wrapper">
          <view class="timeline-item" v-for="rec in recordList" :key="rec.history_id">
            
            <!-- Modern timeline column with date and time -->
            <view class="time-column">
              <text class="date">{{ formatDate(rec.cooked_at).date }}</text>
              <text class="time">{{ formatDate(rec.cooked_at).time }}</text>
            </view>

            <view class="content-column">
              <view class="card" @click="goToRecipeDetail(rec)">
                <image 
                  class="card-img" 
                  :src="getRecipeImage(rec.recipe_name, rec.image_url)" 
                  mode="aspectFill"
                ></image>
                <view class="card-info">
                  <text class="recipe-name">{{ rec.recipe_name }}</text>
                  <view class="meta">
                    <text class="level">🔥 {{ rec.difficulty_level }}</text>
                    <text class="cooking-time" v-if="rec.cooking_time > 0">⏱ {{ rec.cooking_time }}{{ $t('history.minutesUnit') }}</text>
                    <text class="cooking-time" v-else>⏱ —</text>
                  </view>
                  <!-- Visual cooking status -->
                  <text class="status-success">{{ $t('history.statusSuccess') }}</text>
                  <text class="notes" v-if="rec.cooking_notes">{{ $t('history.notesLabel') }}{{ rec.cooking_notes }}</text>
                </view>
              </view>
              <view class="actions">
                <text class="action-btn" @click.stop="editNotes(rec)">
                  {{ rec.cooking_notes ? $t('history.btnEditNotes') : $t('history.btnAddNotes') }}
                </text>
              </view>
            </view>
          </view>
        </view>

        <view class="loading-more" v-if="loading">
          <text>{{ $t('common.loading') }}</text>
        </view>
        <view class="no-more" v-if="!loading && !hasMore && recordList.length > 0">
          <text>{{ $t('history.noMore') }}</text>
        </view>
      </view>
    </scroll-view>

    <!-- Fixed Bottom Tab Bar -->
    <view class="bottom-tab-bar">
      <view class="tab-item" @click="goToHome">
        <text class="icon">🏠</text>
        <text class="label">{{ $t('common.tab.home') }}</text>
      </view>
      <view class="tab-item active">
        <text class="icon">🕒</text>
        <text class="label">{{ $t('common.tab.history') }}</text>
      </view>
      <view class="tab-item tab-item-assistant" @click="goToDialogue">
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
import { ref } from 'vue';
import { onShow } from '@dcloudio/uni-app';
import { useI18n } from 'vue-i18n';
import http from '../../utils/request';
import { getRecipeImage } from '../../utils/recipe-images';

const { t } = useI18n();

const recordList = ref([]);
const page = ref(1);
const pageSize = ref(20);
const hasMore = ref(true);
const loading = ref(false);

// const defaultImg = ... (Removed)

const fetchHistory = async (reset = false) => {
  if (loading.value) return;
  if (reset) {
    page.value = 1;
    recordList.value = [];
    hasMore.value = true;
  }
  
  if (!hasMore.value) return;

  try {
    loading.value = true;
    const res = await http.get('/api/history/list', {
      params: {
        page: page.value,
        page_size: pageSize.value
      }
    });
    
    recordList.value = [...recordList.value, ...res.list];
    hasMore.value = res.has_more;
    page.value += 1;
  } catch (err) {
    console.error('Fetch cooking history failed', err);
  } finally {
    loading.value = false;
  }
};

const loadMore = () => {
  fetchHistory(false);
};

const goToRecipeDetail = (rec) => {
  if (rec.private_recipe_id) {
    uni.navigateTo({ url: `/pages/private-recipe/detail?id=${rec.private_recipe_id}` });
    return;
  }
  if (rec.recipe_id) {
    uni.navigateTo({ url: `/pages/recipe/detail?id=${rec.recipe_id}` });
  }
};

const editNotes = (rec) => {
  uni.showModal({
    title: rec.cooking_notes ? t('history.modalEditTitle') : t('history.modalAddTitle'),
    editable: true,
    placeholderText: rec.cooking_notes || t('history.modalPlaceholder'),
    success: async (res) => {
      if (!res.confirm) return;
      try {
        const content = (res.content || '').trim();
        const saved = await http.put(`/api/history/${rec.history_id}/notes`, {
          cooking_notes: content
        });
        rec.cooking_notes = saved.cooking_notes;
        uni.showToast({ title: t('history.toastSaved'), icon: 'success' });
      } catch (err) {
        console.error('Update cooking notes failed', err);
      }
    }
  });
};

// Robust formatting for ISO and other datetime strings
const formatDate = (rawStr) => {
  if (!rawStr) return { date: t('common.justNow'), time: '' };
  try {
    // Convert T separator to space
    const cleanStr = rawStr.replace('T', ' ');
    const parts = cleanStr.split(' ');
    
    const datePart = parts[0];
    const dateItems = datePart.split('-');
    let formattedDate = datePart;
    if (dateItems.length === 3) {
      formattedDate = `${dateItems[1]}-${dateItems[2]}`; // "05-01"
    }

    let formattedTime = '';
    if (parts.length > 1) {
      const timeItems = parts[1].split(':');
      if (timeItems.length >= 2) {
        formattedTime = `${timeItems[0]}:${timeItems[1]}`; // "21:03"
      }
    }

    return { date: formattedDate, time: formattedTime };
  } catch (e) {
    return { date: rawStr, time: '' };
  }
};

onShow(() => {
  uni.setNavigationBarTitle({ title: t('nav.history') });
  fetchHistory(true);
});

const goToHome = () => {
  uni.navigateTo({ url: '/pages/index/index' });
};

const goToDialogue = () => {
  uni.navigateTo({ url: '/pages/dialogue/index' });
};

const goToShopping = () => {
  uni.navigateTo({ url: '/pages/shopping/index' });
};

const goToProfile = () => {
  uni.navigateTo({ url: '/pages/profile/profile' });
};
</script>

<style lang="scss" scoped>
.history-container {
  height: 100vh;
  background-color: #f7fafc;
}

.loading-state {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 80vh;
  color: $uni-text-color-grey;
  font-size: 14px;
}

.list-scroll {
  height: 100%;

  .list-wrapper {
    padding: 24px 20px 100px;

    .empty-state {
      text-align: center;
      padding: 60px 0;
      color: $uni-text-color-grey;
      font-size: 15px;
    }

    .timeline-wrapper {
      position: relative;

      &::before {
        content: '';
        position: absolute;
        top: 0;
        left: 65px;
        bottom: 0;
        width: 2px;
        background-color: rgba(255, 107, 107, 0.15);
      }

      .timeline-item {
        display: flex;
        margin-bottom: 24px;
        position: relative;

        .time-column {
          width: 55px;
          flex-shrink: 0;
          display: flex;
          flex-direction: column;
          align-items: flex-end;
          padding-top: 12px;
          margin-right: 24px;

          .date {
            font-size: 14px;
            color: $uni-text-color;
            font-weight: bold;
            line-height: 1.2;
          }

          .time {
            font-size: 11px;
            color: $uni-text-color-grey;
            margin-top: 2px;
          }
        }

        .content-column {
          flex: 1;
          background-color: #fff;
          border-radius: 14px;
          overflow: hidden;
          box-shadow: 0 4px 12px rgba(0,0,0,0.03);
          border: 1px solid #edf2f7;
          position: relative;

          /* Center timeline bullet next to each card */
          &::before {
            content: '';
            position: absolute;
            top: 20px;
            left: -19px;
            width: 10px;
            height: 10px;
            background-color: $uni-color-primary;
            border-radius: 5px;
            border: 2px solid #fff;
            box-shadow: 0 0 6px rgba(255, 107, 107, 0.3);
            z-index: 10;
          }

          .card {
            display: flex;
            align-items: stretch;

            .card-img {
              width: 100px;
              height: 100px;
              flex-shrink: 0;
            }

            .card-info {
              padding: 12px 14px;
              display: flex;
              flex-direction: column;
              justify-content: space-between;
              flex: 1;

              .recipe-name {
                font-size: 15px;
                font-weight: bold;
                color: #2d3748;
                margin-bottom: 4px;
                overflow: hidden;
                text-overflow: ellipsis;
                white-space: nowrap;
              }

              .meta {
                display: flex;
                gap: 12px;
                margin-bottom: 8px;

                .level, .cooking-time {
                  font-size: 11px;
                  color: #718096;
                }
              }

              .status-success {
                font-size: 11px;
                color: #ff6b6b;
                font-weight: bold;
              }

              .notes {
                margin-top: 6px;
                font-size: 12px;
                color: $uni-text-color-grey;
                line-height: 1.4;
              }
            }
          }

          .actions {
            padding: 0 14px 12px;
            display: flex;
            justify-content: flex-end;

            .action-btn {
              font-size: 12px;
              color: $uni-color-primary;
              background-color: #fafbfc;
              border: 1px solid #edf2f7;
              padding: 4px 10px;
              border-radius: 12px;
            }
          }
        }
      }
    }

    .loading-more, .no-more {
      text-align: center;
      padding: 24px 0;
      font-size: 12px;
      color: $uni-text-color-grey;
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
