from flask import Flask, render_template, jsonify, request
import threading
import time
import random

# Khởi tạo app Flask làm server backend
app = Flask(__name__)

# Dictionary lưu trữ toàn bộ trạng thái hệ thống (đóng vai trò như bộ nhớ tạm - RAM)
# Khi ráp code thật, các thông số này sẽ do OpenCV và ESP32 cập nhật liên tục vào đây
system_data = {
    "is_running": True,          # Cờ (flag) kiểm soát nút Dừng khẩn cấp
    "cam_status": "2K - 60 FPS",
    "esp_status": "Connected (BLE)",
    "n20_pwm": 150,              # Băm xung PWM (0-255) điều khiển tốc độ rung phễu
    "total_red": 0,
    "total_black": 0,
    "fall_speed": 0              # Vận tốc rơi tự do (cm/s)
}

def simulate_machine_running():
    """
    Hàm này giả lập quá trình máy đang chạy.
    Phải bọc nó trong 1 luồng (thread) riêng để không làm treo cái Web Server.
    """
    global system_data # Khai báo global để có quyền sửa cái dictionary ở ngoài
    
    while True:
        time.sleep(1) # Delay 1s để tránh ăn CPU (100% load)
        
        # Chỉ đếm hạt khi máy không bị khóa bởi nút E-Stop
        if system_data["is_running"]:
            # Tốc độ rung phễu (PWM) quyết định số lượng hạt rơi xuống máng
            drop_rate = system_data["n20_pwm"] / 100 
            
            # Tăng số hạt random dựa theo tốc độ rung
            system_data["total_red"] += random.randint(0, int(2 * drop_rate))
            system_data["total_black"] += random.randint(0, int(1 * drop_rate))
            
            # Gia tốc trọng trường kết hợp ma sát rãnh trượt, random nhẹ cho thực tế
            system_data["fall_speed"] = round(random.uniform(9.5, 10.2), 1)
        else:
            system_data["fall_speed"] = 0 # Máy dừng thì hạt không rơi

@app.route('/')
def home():
    """Route mặc định: Trả về file giao diện HTML cho người dùng"""
    return render_template('index.html')

@app.route('/api/data', methods=['GET'])
def get_data():
    """
    API để Frontend (JavaScript) gọi vào lấy dữ liệu.
    Đóng gói cái dictionary system_data thành chuỗi JSON để gửi qua mạng.
    """
    return jsonify(system_data)

@app.route('/api/control', methods=['POST'])
def control_machine():
    """
    API nhận lệnh điều khiển từ Frontend gửi xuống (Dừng, Chạy, Chỉnh tốc độ...).
    Nhận method POST vì có mang theo gói data (payload).
    """
    global system_data
    command = request.json # Bóc tách cục JSON do web gửi tới
    
    if "action" in command:
        # Xử lý nút DỪNG KHẨN CẤP
        if command["action"] == "estop":
            system_data["is_running"] = False
            system_data["cam_status"] = "PAUSED"
            system_data["n20_pwm"] = 0
            
        # Xử lý nút KHÔI PHỤC
        elif command["action"] == "resume":
            system_data["is_running"] = True
            system_data["cam_status"] = "2K - 60 FPS"
            system_data["n20_pwm"] = 150 # Reset PWM về mức ổn định mặc định
            
        # Xử lý thanh trượt tốc độ động cơ
        elif command["action"] == "set_vibration":
            system_data["n20_pwm"] = int(command["value"])
            
        # Xử lý nút Chụp ảnh
        elif command["action"] == "snapshot":
            # Chỗ này mai mốt nhét code cv2.imwrite() vào để lưu ảnh
            print("Đã nhận lệnh chụp ảnh Snapshot từ giao diện!")
            
    return jsonify({"message": "OK"}), 200 # Trả mã 200 báo hiệu Frontend là đã xử lý xong

if __name__ == '__main__':
    # Tạo 1 luồng (Daemon Thread) chạy ngầm hàm simulate_machine_running.
    # Dùng daemon=True để khi tắt app Python thì luồng này cũng tự chết theo, không bị kẹt rác trong RAM.
    threading.Thread(target=simulate_machine_running, daemon=True).start()
    
    # Khởi chạy server Flask. 
    # host='0.0.0.0' để mở port cho các máy khác trong mạng LAN (điện thoại) truy cập được.
    app.run(debug=True, host='0.0.0.0', port=5000)