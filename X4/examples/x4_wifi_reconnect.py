from machine import Pin
import network
import time
import machine

# 設定國家代碼
network.country('TW') 
wlan = network.WLAN(network.STA_IF)

def hardware_reset_wifi():
    """ 透過 Pin 36 物理重置 RM2 模組 """
    print("⚡ 執行物理斷電重置 Wi-Fi 模組 (Pin 36)...")
    # 初始化 Pin 36 為輸出模式
    wl_en = Pin(36, Pin.OUT)
    
    # 斷電 (LOW)
    wl_en.value(0)  
    time.sleep(0.5) # 給晶片一點時間完全放電
    
    # 重新供電 (HIGH)
    wl_en.value(1)  
    time.sleep(1.0) # 給 RM2 模組一點時間開機初始化
    print("⚡ Wi-Fi 模組已重新開機。")

def connect_wifi(ssid, password):
    # 1. 每次連線前，直接進行最徹底的硬體斷電重啟
    # hardware_reset_wifi()

    # 2. 啟動網卡介面
    wlan.active(True)
    time.sleep(0.5)

    # 3. 嘗試關閉節電模式 (避免 DHCP 卡死)
    try:
        wlan.config(pm=0) 
    except Exception as e:
        pass

    print(f"🔄 嘗試連接至 {ssid}...")
    wlan.connect(ssid, password)

    # 4. 等待連線
    max_wait = 20
    while max_wait > 0:
        status = wlan.status()
        
        if status == 3: 
            break
        elif status < 0:
            break
            
        max_wait -= 1
        print(f"等待連線... (剩餘 {max_wait} 秒, 狀態碼: {status})")
        time.sleep(1)

    # 5. 最終判定
    if wlan.isconnected() and wlan.status() == 3:
        print("✅ WiFi 連線成功！IP:", wlan.ifconfig()[0])
        return True
    else:
        print(f"❌ WiFi 連線失敗 (最終狀態碼: {wlan.status()})")
        return False
    
def disconnect():
    wlan.active(False)
    wl_en = Pin(36, Pin.OUT)    
    # 斷電 (LOW)
    wl_en.value(0)  
    time.sleep(0.5) # 給晶片一點時間完全放電

# ==========================================
# 測試執行區
# ==========================================
if __name__ == '__main__':
    # 請替換為你的 2.4GHz Wi-Fi 資訊
    WIFI_SSID = "GINA_F1-2"
    WIFI_PASS = "0905732777"
    
    hardware_reset_wifi()
    
    success = connect_wifi(WIFI_SSID, WIFI_PASS)
    
    if success:
        print("準備執行小車主程式...")
        # 這裡放你的四輪控制程式
    else:
        print("請檢查 Wi-Fi 設定。")
    
    time.sleep(3)
    print('斷開 Wi-Fi 連')
    disconnect()