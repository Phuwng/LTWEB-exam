from flask import Flask, request, jsonify, render_template
import sqlite3
import json
import os

app = Flask(__name__)

# Câu 1a: Cấu hình tên biến trỏ tới cơ sở dữ liệu ShoppingDB.db [cite: 18]
DB_FILE = 'ShoppingDB.db'

def get_db_connection():
    """Thiết lập kết nối tới SQLite database"""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # Giúp truy xuất dữ liệu theo tên cột
    return conn

# Câu 1b: Hàm Index hiển thị thông tin sinh viên [cite: 19]
@app.route('/')
def index():
    # Sinh viên thay đổi thông tin cá nhân tại đây [cite: 20]
    return "STT: 01 | Họ và Tên: Nguyễn Văn A | Mã Đề: 1"

# Câu 2a: Lấy toàn bộ danh sách Customer (GET) [cite: 23, 24]
@app.route('/Customers', methods=['GET'])
def get_Customer():
    conn = get_db_connection()
    customers = conn.execute('SELECT * FROM Customers').fetchall()
    conn.close()
    # Chuyển đổi dữ liệu sang dạng danh sách JSON [cite: 24]
    return jsonify([dict(row) for row in customers])

# Câu 2b: Xóa một Customer theo ID (DELETE) [cite: 24, 25]
@app.route('/Customers/<int:id>', methods=['DELETE'])
def delete_Customer(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM Customers WHERE customer_id = ?', (id,))
    conn.commit()
    conn.close()
    return jsonify({"message": f"Đã xóa khách hàng có ID: {id}"}), 200

# Câu 3a: Thêm Customer mới và trả về ID mới nhất (POST) [cite: 27, 28]
@app.route('/Customers', methods=['POST'])
def add_Customer():
    data = request.json
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('''INSERT INTO Customers (first_name, last_name, company, address, email) 
                   VALUES (?, ?, ?, ?, ?)''', 
                (data['first_name'], data['last_name'], data['company'], data['address'], data['email']))
    new_id = cur.lastrowid # Lấy ID vừa được tạo [cite: 28]
    conn.commit()
    conn.close()
    return jsonify({"customer_id": new_id}), 201

# Câu 3b: Cập nhật thông tin Customer (PUT) [cite: 29, 30]
@app.route('/Customers/<int:id>', methods=['PUT'])
def update_Customer(id):
    data = request.json
    conn = get_db_connection()
    conn.execute('''UPDATE Customers SET first_name=?, last_name=?, company=?, address=?, email=? 
                    WHERE customer_id=?''',
                 (data['first_name'], data['last_name'], data['company'], 
                  data['address'], data['email'], id))
    conn.commit()
    conn.close()
    return jsonify({"message": "Cập nhật thành công"})

# --- CÂU 4: SÁNG TẠO API MỚI (CÓ COMMENT CHI TIẾT) --- [cite: 31, 32]

# Câu 4a: Kiểm tra tồn tại qua Email và FirstName [cite: 33]
@app.route('/Customers/Verify', methods=['GET'])
def verify_customer():
    # Nhận tham số từ query string (ví dụ: /Customers/Verify?email=abc@gmail.com&first_name=John)
    email = request.args.get('email')
    f_name = request.args.get('first_name')
    
    conn = get_db_connection()
    # Tìm kiếm bản ghi khớp chính xác cả 2 điều kiện
    result = conn.execute('SELECT * FROM Customers WHERE email=? AND first_name=?', 
                         (email, f_name)).fetchone()
    conn.close()
    
    # Trả về kết quả Boolean chỉ ra có tồn tại hay không [cite: 33]
    return jsonify({"is_present": result is not None})

# Câu 4b: Tìm kiếm gần đúng trên nhiều trường dữ liệu [cite: 34, 35]
@app.route('/Customers/Search', methods=['GET'])
def search_customer():
    # Nhận chuỗi tìm kiếm từ người dùng
    keyword = f"%{request.args.get('keyword')}%"
    
    conn = get_db_connection()
    # Sử dụng toán tử LIKE và OR để tìm kiếm gần đúng trên tất cả các cột [cite: 35]
    results = conn.execute('''SELECT * FROM Customers WHERE 
                              first_name LIKE ? OR last_name LIKE ? OR 
                              company LIKE ? OR address LIKE ? OR email LIKE ?''', 
                           (keyword, keyword, keyword, keyword, keyword)).fetchall()
    conn.close()
    return jsonify([dict(row) for row in results])

# Câu 4c: Lấy danh sách đơn hàng của khách hàng [cite: 36]
@app.route('/Customers/<int:id>/Orders', methods=['GET'])
def get_orders_by_customer(id):
    """Truy xuất các đơn hàng liên kết với CustomerID cụ thể"""
    conn = get_db_connection()
    # Thực hiện truy vấn bảng Orders (giả định bảng này tồn tại trong CSDL) [cite: 36]
    orders = conn.execute('SELECT * FROM Orders WHERE customer_id = ?', (id,)).fetchall()
    conn.close()
    return jsonify([dict(row) for row in orders])

# Câu 4d: Nhập danh sách khách hàng hàng loạt [cite: 37]
@app.route('/Customers/Batch', methods=['POST'])
def batch_insert():
    """Nhận vào một mảng các đối tượng khách hàng và lưu toàn bộ vào DB"""
    customers_list = request.json # Nhận danh sách từ client [cite: 37]
    
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        # Lặp qua từng phần tử trong danh sách để insert [cite: 37]
        for c in customers_list:
            cur.execute('INSERT INTO Customers (first_name, last_name, company, address, email) VALUES (?,?,?,?,?)',
                        (c['first_name'], c['last_name'], c['company'], c['address'], c['email']))
        conn.commit()
        return jsonify({"status": "success", "count": len(customers_list)}), 201
    except Exception as e:
        conn.rollback()
        return jsonify({"status": "error", "message": str(e)}), 400
    finally:
        conn.close()

# Câu 5: Giao diện hiển thị dữ liệu [cite: 38, 39]
@app.route('/View')
def view_page():
    # Trả về file HTML để hiển thị danh sách 
    return render_template('display.html')

if __name__ == '__main__':
    # Chạy ứng dụng Flask
    app.run(debug=True, port=5000)