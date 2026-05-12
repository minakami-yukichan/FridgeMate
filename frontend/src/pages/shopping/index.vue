<template>
  <view class="shopping-container">
    <view class="header-section">
      <view class="quick-add-row">
        <input
          class="add-field name"
          type="text"
          v-model="newItemName"
          :placeholder="$t('shopping.placeholderName')"
          @confirm="addShoppingItem"
        />
        <input
          class="add-field qty"
          type="digit"
          v-model="newItemQty"
          :placeholder="$t('shopping.placeholderQty')"
          @confirm="addShoppingItem"
        />
        <input
          class="add-field unit"
          type="text"
          v-model="newItemUnit"
          :placeholder="$t('shopping.placeholderUnit')"
          @confirm="addShoppingItem"
        />
        <button class="add-btn" @click="addShoppingItem">+</button>
      </view>
    </view>

    <!-- Main List Scroll -->
    <scroll-view class="list-scroll" scroll-y="true" @scrolltolower="loadMore">
      <view class="list-wrapper">
        <view class="empty-state" v-if="!loading && shoppingList.length === 0">
          <text>{{ $t('shopping.emptyState') }}</text>
        </view>

        <view
          class="shopping-item"
          v-for="item in shoppingList"
          :key="item.item_id"
          :class="{ checked: item.checked }"
        >
          <view class="item-top">
            <view class="item-left" @click="toggleChecked(item)">
              <!-- Custom checkbox visual -->
              <view class="checkbox" :class="{ active: item.checked }">
                <text v-if="item.checked">✓</text>
              </view>
              <view class="info">
                <text class="item-name">{{ item.ingredient_name }}</text>
                <text class="item-qty">{{ item.quantity }} {{ item.unit }}</text>
              </view>
            </view>

            <!-- Action buttons -->
            <view class="item-right">
              <view
                class="bought-btn"
                :class="{ loading: buyingItem[item.item_id] }"
                @click.stop="markAsBought(item)"
              >
                <text class="bought-label">{{ buyingItem[item.item_id] ? '…' : $t('shopping.btnBought') }}</text>
              </view>
              <text class="del-btn" @click.stop="deleteItem(item)">🗑️</text>
            </view>
          </view>

          <!-- Category selector -->
          <view class="item-category-row">
            <text class="category-label">{{ $t('shopping.categoryLabel') }}</text>
            <picker class="category-picker" :range="CATEGORIES" @change="(e) => onCategoryChange(item, e)">
              <view class="picker-box">
                <text class="picker-text">{{ item.ingredient_category || $t('shopping.placeholderSelect') }}</text>
                <text class="picker-arrow">▼</text>
              </view>
            </picker>
          </view>
        </view>

        <view class="loading-more" v-if="loading">
          <text>{{ $t('common.loading') }}</text>
        </view>
        <view class="no-more" v-if="!loading && !hasMore && shoppingList.length > 0">
          <text>{{ $t('common.noMore') }}</text>
        </view>
      </view>
    </scroll-view>

    <!-- Batch add to inventory action bar -->
    <view class="batch-action-bar" v-if="checkedCount > 0">
      <view class="action-info">
        <text class="checked-count">{{ $t('shopping.selectedCount', { count: checkedCount }) }}</text>
      </view>
      <button class="batch-btn" @click="batchAddToInventory" :loading="batchLoading">
        {{ batchLoading ? '…' : $t('shopping.btnBatchAdd') }}
      </button>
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
      <view class="tab-item tab-item-assistant" @click="goToDialogue">
        <text class="icon">🤖</text>
        <text class="label">{{ $t('common.tab.assistant') }}</text>
      </view>
      <view class="tab-item active">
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
import { ref, computed } from 'vue';
import { onShow } from '@dcloudio/uni-app';
import { useI18n } from 'vue-i18n';
import i18n from '../../i18n/index';
import http from '../../utils/request';

const { t } = useI18n();

const shoppingList = ref([]);
const newItemName = ref('');
const newItemQty = ref('');
const newItemUnit = ref('');
const page = ref(1);
const pageSize = ref(20);
const hasMore = ref(true);
const loading = ref(false);

const CATEGORIES = computed(() => {
  const locale = i18n.global.locale.value;
  const msgs = i18n.global.getLocaleMessage(locale);
  const cats = msgs?.shopping?.categories;
  return Array.isArray(cats) ? cats : [];
});
const buyingItem = ref({});
const batchLoading = ref(false);

const fetchShopping = async (reset = false) => {
  if (loading.value) return;
  if (reset) {
    page.value = 1;
    shoppingList.value = [];
    hasMore.value = true;
  }
  
  if (!hasMore.value) return;

  try {
    loading.value = true;
    const res = await http.get('/api/shopping-list', {
      params: {
        page: page.value,
        page_size: pageSize.value
      }
    });
    
    shoppingList.value = [...shoppingList.value, ...res.list];
    hasMore.value = res.has_more;
    page.value += 1;
  } catch (err) {
    console.error('Fetch shopping failed', err);
  } finally {
    loading.value = false;
  }
};

const addShoppingItem = async () => {
  const name = newItemName.value.trim();
  const qtyRaw = newItemQty.value.trim();
  const unit = (newItemUnit.value.trim() || '份');

  if (!name) {
    uni.showToast({ title: '请填写名称', icon: 'none' });
    return;
  }
  const quantity = qtyRaw === '' ? 1 : parseFloat(qtyRaw);
  if (Number.isNaN(quantity) || quantity <= 0) {
    uni.showToast({ title: '数量需为大于 0 的数字', icon: 'none' });
    return;
  }

  try {
    await http.post('/api/shopping-list', {
      ingredient_name: name,
      quantity,
      unit
    });
    newItemName.value = '';
    newItemQty.value = '';
    newItemUnit.value = '';
    uni.showToast({ title: '添加成功', icon: 'success' });
    fetchShopping(true);
  } catch (err) {
    console.error('Add shopping item failed', err);
  }
};

const toggleChecked = async (item) => {
  try {
    const nextStatus = !item.checked;
    await http.put(`/api/shopping-list/${item.item_id}`, {
      checked: nextStatus
    });
    item.checked = nextStatus;
  } catch (err) {
    console.error('Toggle checked failed', err);
  }
};

const markAsBought = async (item) => {
  if (buyingItem.value[item.item_id]) return;

  if (!item.ingredient_category) {
    uni.showToast({ title: t('shopping.errorSelectCategory'), icon: 'none' });
    return;
  }

  buyingItem.value = { ...buyingItem.value, [item.item_id]: true };
  try {
    await http.post('/api/inventory/add', {
      ingredient_name: item.ingredient_name,
      ingredient_category: item.ingredient_category,
      quantity: item.quantity,
      unit: item.unit
    });
    await http.delete(`/api/shopping-list/${item.item_id}`);
    shoppingList.value = shoppingList.value.filter(i => i.item_id !== item.item_id);
    uni.showToast({ title: t('shopping.toastAddedToInventory'), icon: 'success' });
  } catch (err) {
    console.error('Mark as bought failed', err);
  } finally {
    buyingItem.value = { ...buyingItem.value, [item.item_id]: false };
  }
};

const deleteItem = async (item) => {
  uni.showModal({
    title: t('shopping.modalDeleteTitle'),
    content: t('shopping.modalDeleteContent', { name: item.ingredient_name }),
    success: async (res) => {
      if (res.confirm) {
        try {
          await http.delete(`/api/shopping-list/${item.item_id}`);
          uni.showToast({ title: t('shopping.toastDeleteSuccess'), icon: 'success' });
          fetchShopping(true);
        } catch (err) {
          console.error('Delete shopping item failed', err);
        }
      }
    }
  });
};

const onCategoryChange = (item, e) => {
  const cats = CATEGORIES.value;
  item.ingredient_category = cats[e.detail.value];
};

const loadMore = () => {
  fetchShopping(false);
};

const checkedCount = computed(() => {
  return shoppingList.value.filter(item => item.checked).length;
});

const batchAddToInventory = async () => {
  const checkedItems = shoppingList.value.filter(item => item.checked);
  if (!checkedItems.length) {
    uni.showToast({ title: t('shopping.errorSelectItems'), icon: 'none' });
    return;
  }

  // Check if all items have a category selected
  const unselectedItems = checkedItems.filter(item => !item.ingredient_category);
  if (unselectedItems.length > 0) {
    uni.showToast({
      title: t('shopping.errorSelectCategoryBatch') + ': ' + unselectedItems.map(i => i.ingredient_name).join('、'),
      icon: 'none'
    });
    return;
  }

  batchLoading.value = true;
  let successCount = 0;
  let failCount = 0;

  try {
    for (const item of checkedItems) {
      try {
        // Add to inventory
        await http.post('/api/inventory/add', {
          ingredient_name: item.ingredient_name,
          ingredient_category: item.ingredient_category,
          quantity: item.quantity,
          unit: item.unit
        });
        // Remove from shopping list
        await http.delete(`/api/shopping-list/${item.item_id}`);
        successCount++;
      } catch (err) {
        console.error(`Failed to add ${item.ingredient_name}:`, err);
        failCount++;
      }
    }

    // Remove successfully added items from local list
    shoppingList.value = shoppingList.value.filter(
      item => !checkedItems.some(checked => checked.item_id === item.item_id)
    );

    let message = t('shopping.toastBatchSuccess', { count: successCount });
    if (failCount > 0) {
      message += t('shopping.toastBatchFail', { count: failCount });
    }
    uni.showToast({ title: message, icon: successCount > 0 ? 'success' : 'none' });
  } catch (err) {
    console.error('Batch add to inventory failed', err);
    uni.showToast({ title: t('shopping.errorBatchFailed'), icon: 'none' });
  } finally {
    batchLoading.value = false;
  }
};

onShow(() => {
  uni.setNavigationBarTitle({ title: t('nav.shopping') });
  fetchShopping(true);
});

const goToHome = () => {
  uni.navigateTo({ url: '/pages/index/index' });
};

const goToHistory = () => {
  uni.navigateTo({ url: '/pages/history/index' });
};

const goToDialogue = () => {
  uni.navigateTo({ url: '/pages/dialogue/index' });
};

const goToProfile = () => {
  uni.navigateTo({ url: '/pages/profile/profile' });
};
</script>

<style lang="scss" scoped>
.shopping-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: #f7fafc;
}

.header-section {
  padding: 16px 20px;
  background-color: #ffffff;
  border-bottom: 1px solid #f0f0f0;

  .quick-add-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;

    .add-field {
      background-color: #f7fafc;
      border: 1px solid #edf2f7;
      border-radius: 10px;
      height: 40px;
      padding: 0 10px;
      font-size: 13px;
      box-sizing: border-box;
    }

    .add-field.name {
      flex: 1 1 40%;
      min-width: 100px;
    }

    .add-field.qty {
      width: 72px;
      flex: 0 0 auto;
    }

    .add-field.unit {
      width: 64px;
      flex: 0 0 auto;
    }

    .add-btn {
      width: 40px;
      height: 40px;
      line-height: 38px;
      background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
      color: #ffffff;
      font-size: 22px;
      font-weight: bold;
      border-radius: 10px;
      border: none;
      box-shadow: 0 4px 10px rgba(255, 107, 107, 0.3);
      display: flex;
      justify-content: center;
      align-items: center;
      flex: 0 0 auto;

      &:active {
        transform: scale(0.96);
      }
    }
  }
}

.list-scroll {
  flex: 1;
  overflow: hidden;

  .list-wrapper {
    padding: 16px 20px 160px;

    .empty-state {
      text-align: center;
      padding: 60px 0;
      color: $uni-text-color-grey;
      font-size: 15px;
    }

    .shopping-item {
      background-color: #ffffff;
      border-radius: 12px;
      padding: 14px 16px;
      margin-bottom: 12px;
      display: flex;
      flex-direction: column;
      box-shadow: 0 2px 8px rgba(0,0,0,0.02);
      border: 1px solid #f7fafc;
      transition: opacity 0.3s ease;

      &.checked {
        opacity: 0.6;

        .item-name {
          text-decoration: line-through;
          color: #a0aec0;
        }

        .item-qty {
          color: #cbd5e0;
        }
      }

      .item-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 10px;
      }

      .item-left {
        display: flex;
        align-items: center;
        flex: 1;
        cursor: pointer;

        .checkbox {
          width: 20px;
          height: 20px;
          border-radius: 10px;
          border: 2px solid #e2e8f0;
          display: flex;
          align-items: center;
          justify-content: center;
          color: #fff;
          font-size: 11px;
          margin-right: 14px;
          flex-shrink: 0;

          &.active {
            background-color: $uni-color-success;
            border-color: $uni-color-success;
          }
        }

        .info {
          display: flex;
          flex-direction: column;

          .item-name {
            font-size: 15px;
            font-weight: bold;
            color: #2d3748;
            margin-bottom: 2px;
          }

          .item-qty {
            font-size: 12px;
            color: #718096;
          }
        }
      }

      .item-right {
        display: flex;
        align-items: center;
        gap: 10px;

        .bought-btn {
          height: 30px;
          padding: 0 10px;
          background: linear-gradient(135deg, #48bb78 0%, #68d391 100%);
          border-radius: 15px;
          display: flex;
          align-items: center;
          justify-content: center;
          box-shadow: 0 2px 6px rgba(72, 187, 120, 0.3);
          transition: transform 0.15s ease;

          &:active {
            transform: scale(0.94);
          }

          &.loading {
            background: #e2e8f0;
            box-shadow: none;
          }

          .bought-label {
            color: #fff;
            font-size: 12px;
            font-weight: bold;
          }
        }

        .del-btn {
          font-size: 16px;
          color: #e53e3e;
          padding: 8px;
          cursor: pointer;
        }
      }

      .item-category-row {
        display: flex;
        align-items: center;
        gap: 10px;
        padding-top: 10px;
        border-top: 1px solid #edf2f7;

        .category-label {
          font-size: 12px;
          color: #718096;
          font-weight: bold;
          min-width: 40px;
        }

        .category-picker {
          flex: 1;

          .picker-box {
            display: flex;
            align-items: center;
            justify-content: space-between;
            background-color: #f7fafc;
            border: 1px solid #edf2f7;
            border-radius: 8px;
            padding: 6px 12px;
            height: 32px;

            .picker-text {
              font-size: 13px;
              color: #2d3748;
              font-weight: 500;
            }

            .picker-arrow {
              font-size: 10px;
              color: #a0aec0;
              margin-left: 8px;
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

.batch-action-bar {
  position: fixed;
  bottom: 64px;
  left: 0;
  right: 0;
  background-color: #ffffff;
  border-top: 1px solid #edf2f7;
  padding: 12px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: 0 -2px 10px rgba(0, 0, 0, 0.04);
  z-index: 99;

  .action-info {
    display: flex;
    align-items: center;

    .checked-count {
      font-size: 14px;
      color: #2d3748;
      font-weight: bold;
    }
  }

  .batch-btn {
    height: 40px;
    line-height: 40px;
    background: linear-gradient(135deg, #4a90e2 0%, #357abd 100%);
    color: #ffffff;
    font-size: 14px;
    font-weight: bold;
    border-radius: 20px;
    border: none;
    padding: 0 20px;
    box-shadow: 0 4px 12px rgba(74, 144, 226, 0.3);
    transition: transform 0.15s ease;

    &:active {
      transform: scale(0.96);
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
