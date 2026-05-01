<template>
  <view class="shopping-container">
    <view class="header-section">
      <view class="quick-add">
        <input 
          class="add-input" 
          type="text" 
          v-model="newItemName" 
          placeholder="添加购物计划, 如: 大白菜 1颗" 
          @confirm="addShoppingItem"
        />
        <button class="add-btn" @click="addShoppingItem">+</button>
      </view>
    </view>

    <!-- Main List Scroll -->
    <scroll-view class="list-scroll" scroll-y="true" @scrolltolower="loadMore">
      <view class="list-wrapper">
        <view class="empty-state" v-if="!loading && shoppingList.length === 0">
          <text>清单里空空如也，快去加点吧~</text>
        </view>

        <view 
          class="shopping-item" 
          v-for="item in shoppingList" 
          :key="item.item_id"
          :class="{ checked: item.checked }"
        >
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
            <text class="del-btn" @click.stop="deleteItem(item)">🗑️</text>
          </view>
        </view>

        <view class="loading-more" v-if="loading">
          <text>加载中...</text>
        </view>
        <view class="no-more" v-if="!loading && !hasMore && shoppingList.length > 0">
          <text>没有更多了</text>
        </view>
      </view>
    </scroll-view>

  </view>
</template>

<script setup>
import { ref } from 'vue';
import { onShow } from '@dcloudio/uni-app';
import http from '../../utils/request';

const shoppingList = ref([]);
const newItemName = ref('');
const page = ref(1);
const pageSize = ref(20);
const hasMore = ref(true);
const loading = ref(false);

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
  const content = newItemName.value.trim();
  if (!content) return;

  // Simple string parsing to match '西红柿 2个'
  const parts = content.split(' ');
  const name = parts[0];
  let quantity = 1;
  let unit = '份';

  if (parts.length > 1) {
    // Attempt parsing numeric
    const parsedQty = parseFloat(parts[1]);
    if (!isNaN(parsedQty)) {
      quantity = parsedQty;
      // Get remaining string as unit, e.g. "2g" -> "g", or next word
      const rem = parts[1].replace(/[0-9.]/g, '');
      if (rem) {
        unit = rem;
      } else if (parts.length > 2) {
        unit = parts[2];
      }
    } else {
      unit = parts[1];
    }
  }

  try {
    await http.post('/api/shopping-list', {
      ingredient_name: name,
      quantity,
      unit
    });
    newItemName.value = '';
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

const deleteItem = async (item) => {
  uni.showModal({
    title: '确认删除',
    content: `确认从清单中删除 "${item.ingredient_name}" 吗？`,
    success: async (res) => {
      if (res.confirm) {
        try {
          await http.delete(`/api/shopping-list/${item.item_id}`);
          uni.showToast({ title: '删除成功', icon: 'success' });
          fetchShopping(true);
        } catch (err) {
          console.error('Delete shopping item failed', err);
        }
      }
    }
  });
};

const loadMore = () => {
  fetchShopping(false);
};

onShow(() => {
  fetchShopping(true);
});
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

  .quick-add {
    display: flex;
    gap: 12px;

    .add-input {
      flex: 1;
      background-color: #f7fafc;
      border: 1px solid #edf2f7;
      border-radius: 20px;
      height: 44px;
      padding: 0 16px;
      font-size: 14px;
    }

    .add-btn {
      width: 44px;
      height: 44px;
      line-height: 42px;
      background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
      color: #ffffff;
      font-size: 24px;
      font-weight: bold;
      border-radius: 22px;
      border: none;
      box-shadow: 0 4px 10px rgba(255, 107, 107, 0.3);
      display: flex;
      justify-content: center;
      align-items: center;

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
    padding: 16px 20px 40px;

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
      justify-content: space-between;
      align-items: center;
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
        .del-btn {
          font-size: 16px;
          color: #e53e3e;
          padding: 8px;
          cursor: pointer;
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
</style>
