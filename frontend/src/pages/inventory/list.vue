<template>
  <view class="inventory-container">
    <!-- Header / Search -->
    <view class="header-section">
      <view class="search-bar">
        <input 
          class="search-input" 
          type="text" 
          v-model="keyword" 
          placeholder="搜索食材..." 
          @confirm="onSearch"
        />
        <text class="search-icon">🔍</text>
      </view>
    </view>

    <!-- Tabs for status filtering -->
    <view class="tabs">
      <view 
        class="tab-item" 
        :class="{ active: currentTab === '' }" 
        @click="switchTab('')"
      >全部</view>
      <view 
        class="tab-item" 
        :class="{ active: currentTab === 'fresh' }" 
        @click="switchTab('fresh')"
      >新鲜</view>
      <view 
        class="tab-item" 
        :class="{ active: currentTab === 'low' }" 
        @click="switchTab('low')"
      >库存紧张</view>
      <view 
        class="tab-item" 
        :class="{ active: currentTab === 'expiring' }" 
        @click="switchTab('expiring')"
      >快过期</view>
    </view>

    <!-- Inventory List -->
    <scroll-view 
      class="list-scroll" 
      scroll-y="true" 
      @scrolltolower="loadMore"
    >
      <view class="list-wrapper">
        <view class="empty-state" v-if="!loading && inventoryList.length === 0">
          <text>空空如也，快去买点食材吧~</text>
        </view>

        <view class="inventory-item" v-for="item in inventoryList" :key="item.inventory_id">
          <view class="item-left">
            <text class="item-name">{{ item.ingredient_name }}</text>
            <view class="item-meta">
              <text class="category-tag">{{ item.ingredient_category }}</text>
              <text class="date-text" v-if="item.purchase_date">
                购买日: {{ item.purchase_date }}
              </text>
              <text class="date-text" v-if="item.expiry_date">
                过期日: {{ item.expiry_date }}
              </text>
            </view>
            <!-- Action buttons for Edit and Delete -->
            <view class="actions-row">
              <text class="action-btn edit-btn" @click.stop="editQuantity(item)">✏️ 修改数量</text>
              <text class="action-btn delete-btn" @click.stop="deleteItem(item)">🗑️ 删除</text>
            </view>
          </view>
          
          <view class="item-right">
            <view class="quantity-box">
              <text class="num">{{ item.quantity }}</text>
              <text class="unit">{{ item.unit }}</text>
            </view>
            <view class="status-badge" :class="getStatusClass(item.status)">
              {{ getStatusText(item.status) }}
            </view>
          </view>
        </view>
        
        <view class="loading-more" v-if="loading">
          <text>加载中...</text>
        </view>
        <view class="no-more" v-if="!loading && !hasMore && inventoryList.length > 0">
          <text>没有更多了</text>
        </view>
      </view>
    </scroll-view>

    <!-- Floating Action Button for Add -->
    <view class="fab" @click="goToAdd">
      <text class="fab-icon">+</text>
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
      <view class="tab-item tab-item-assistant" @click="goToDialogue">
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
import { onShow } from '@dcloudio/uni-app';
import http from '../../utils/request';

const inventoryList = ref([]);
const keyword = ref('');
const currentTab = ref('');
const page = ref(1);
const pageSize = ref(20);
const hasMore = ref(true);
const loading = ref(false);

const fetchInventory = async (reset = false) => {
  if (loading.value) return;
  if (reset) {
    page.value = 1;
    inventoryList.value = [];
    hasMore.value = true;
  }
  
  if (!hasMore.value) return;

  try {
    loading.value = true;
    const params = {
      page: page.value,
      page_size: pageSize.value
    };
    if (keyword.value) params.keyword = keyword.value;
    if (currentTab.value) params.status = currentTab.value;

    const res = await http.get('/api/inventory', { params });
    
    inventoryList.value = [...inventoryList.value, ...res.list];
    hasMore.value = res.has_more;
    page.value += 1;
  } catch (err) {
    console.error('Fetch inventory failed', err);
  } finally {
    loading.value = false;
  }
};

const onSearch = () => {
  fetchInventory(true);
};

const switchTab = (tab) => {
  if (currentTab.value === tab) return;
  currentTab.value = tab;
  fetchInventory(true);
};

const loadMore = () => {
  fetchInventory(false);
};

const goToAdd = () => {
  uni.navigateTo({ url: '/pages/inventory/add' });
};

// Edit item quantity via popup dialog
const editQuantity = (item) => {
  uni.showModal({
    title: `修改 ${item.ingredient_name} 数量`,
    editable: true,
    placeholderText: `当前数量: ${item.quantity}`,
    success: async (res) => {
      if (res.confirm && res.content) {
        const newQuantity = parseFloat(res.content);
        if (isNaN(newQuantity) || newQuantity < 0) {
          uni.showToast({ title: '请输入有效的数量', icon: 'none' });
          return;
        }

        try {
          await http.put(`/api/inventory/update/${item.inventory_id}`, {
            quantity: newQuantity
          });
          uni.showToast({ title: '修改成功', icon: 'success' });
          fetchInventory(true); // Refresh
        } catch (err) {
          console.error('Update inventory failed', err);
        }
      }
    }
  });
};

// Delete item via confirmation dialog
const deleteItem = (item) => {
  uni.showModal({
    title: '确认删除',
    content: `您确定要从食材库中移除 "${item.ingredient_name}" 吗？`,
    success: async (res) => {
      if (res.confirm) {
        try {
          await http.delete(`/api/inventory/delete/${item.inventory_id}`);
          uni.showToast({ title: '删除成功', icon: 'success' });
          fetchInventory(true); // Refresh
        } catch (err) {
          console.error('Delete inventory failed', err);
        }
      }
    }
  });
};

onShow(() => {
  fetchInventory(true);
});

// Helpers
const getStatusClass = (status) => {
  switch (status) {
    case 'fresh': return 'bg-success';
    case 'low': return 'bg-warning';
    case 'empty': return 'bg-grey';
    case 'expiring': return 'bg-error';
    case 'expired': return 'bg-error-dark';
    default: return 'bg-grey';
  }
};

const getStatusText = (status) => {
  switch (status) {
    case 'fresh': return '新鲜';
    case 'low': return '紧张';
    case 'empty': return '用完';
    case 'expiring': return '快过期';
    case 'expired': return '已过期';
    default: return status || '';
  }
};

const goToHome = () => {
  uni.navigateTo({ url: '/pages/index/index' });
};

const goToHistory = () => {
  uni.navigateTo({ url: '/pages/history/index' });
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
.inventory-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: $uni-bg-color-grey;
}

.header-section {
  padding: 16px 20px 10px;
  background-color: #fff;

  .search-bar {
    position: relative;
    background-color: #f5f6f8;
    border-radius: 20px;
    height: 40px;
    display: flex;
    align-items: center;
    padding: 0 16px;

    .search-icon {
      font-size: 16px;
      margin-right: 8px;
    }

    .search-input {
      flex: 1;
      height: 100%;
      font-size: 14px;
    }
  }
}

.tabs {
  display: flex;
  background-color: #fff;
  border-bottom: 1px solid #f0f0f0;
  padding: 0 10px;

  .tab-item {
    flex: 1;
    text-align: center;
    padding: 12px 0;
    font-size: 14px;
    color: $uni-text-color-grey;
    position: relative;
    transition: all 0.3s;

    &.active {
      color: $uni-color-primary;
      font-weight: bold;

      &::after {
        content: '';
        position: absolute;
        bottom: 0;
        left: 50%;
        transform: translateX(-50%);
        width: 20px;
        height: 3px;
        background-color: $uni-color-primary;
        border-radius: 2px;
      }
    }
  }
}

.list-scroll {
  flex: 1;
  overflow: hidden;

  .list-wrapper {
    padding: 16px 20px 80px;

    .empty-state {
      text-align: center;
      padding: 60px 0;
      color: $uni-text-color-grey;
      font-size: 15px;
    }

    .inventory-item {
      background-color: #fff;
      border-radius: $uni-border-radius-lg;
      padding: 16px;
      margin-bottom: 12px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      box-shadow: 0 2px 8px rgba(0,0,0,0.03);

      .item-left {
        display: flex;
        flex-direction: column;

        .item-name {
          font-size: 16px;
          font-weight: bold;
          color: $uni-text-color;
          margin-bottom: 6px;
        }

        .item-meta {
          display: flex;
          align-items: center;
          gap: 10px;

          .category-tag {
            font-size: 11px;
            color: #666;
            background-color: #f0f0f0;
            padding: 2px 6px;
            border-radius: 4px;
          }

          .date-text {
            font-size: 12px;
            color: $uni-text-color-grey;
          }
        }

        .actions-row {
          display: flex;
          gap: 12px;
          margin-top: 10px;

          .action-btn {
            font-size: 12px;
            color: $uni-text-color-grey;
            background-color: #fafbfc;
            border: 1px solid #edf2f7;
            padding: 4px 10px;
            border-radius: 12px;
            cursor: pointer;
            transition: all 0.2s;

            &:active {
              background-color: #edf2f7;
            }
          }

          .edit-btn {
            color: $uni-color-primary;
          }

          .delete-btn {
            color: #ff3b30;
          }
        }
      }

      .item-right {
        display: flex;
        flex-direction: column;
        align-items: flex-end;

        .quantity-box {
          margin-bottom: 6px;
          .num {
            font-size: 20px;
            font-weight: bold;
            color: $uni-text-color;
          }
          .unit {
            font-size: 12px;
            color: $uni-text-color-grey;
            margin-left: 2px;
          }
        }

        .status-badge {
          font-size: 10px;
          padding: 3px 8px;
          border-radius: 10px;
          color: #fff;
          font-weight: bold;
        }
      }
    }

    .loading-more, .no-more {
      text-align: center;
      padding: 20px 0;
      font-size: 12px;
      color: $uni-text-color-grey;
    }
  }
}

.fab {
  position: fixed;
  right: 24px;
  bottom: 100px;
  width: 56px;
  height: 56px;
  background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
  border-radius: 28px;
  display: flex;
  justify-content: center;
  align-items: center;
  box-shadow: 0 6px 16px rgba(255, 107, 107, 0.4);
  transition: transform 0.2s;

  &:active {
    transform: scale(0.95);
  }

  .fab-icon {
    color: #fff;
    font-size: 32px;
    font-weight: 300;
    line-height: 1;
    margin-top: -4px;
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

/* Status colors */
.bg-success { background-color: $uni-color-success; }
.bg-warning { background-color: $uni-color-warning; }
.bg-error { background-color: $uni-color-error; }
.bg-error-dark { background-color: #b33939; }
.bg-grey { background-color: #cccccc; }
</style>
