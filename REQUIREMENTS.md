==================================================
โจทย์ทดสอบ: Mini Parcel & Status Tracker
==================================================
ให้พัฒนาเว็บแอปพลิเคชันขนาดเล็กสำหรับบันทึกและติดตามสถานะพัสดุ โดยมีรายละเอียดดังนี้

1. Tech Stack ที่ใช้งาน
- Frontend (เลือก 1 ตัว): Vue + Vuetify หรือ React (ใช้ TypeScript)
- Backend (เลือก 1 ตัว): Golang (Echo) หรือ Python (FastAPI)
- Database & Cache (บังคับทั้งคู่): PostgreSQL และ Redis
- Infrastructure & Tools: Docker Compose และ Git

2. ขอบเขตการทำงานหลัก (Functional Requirements)

โครงสร้างข้อมูลพัสดุ (Parcel)
- อย่างน้อยต้องมี: id, tracking_number (ห้ามซ้ำ), sender_name, receiver_name, destination, status, created_at, updated_at

Backend API
- สร้างรายการพัสดุใหม่ (สถานะเริ่มต้นเป็น PENDING เสมอ และตรวจสอบข้อมูลเบื้องต้นไม่ให้เป็นค่าว่าง)
- ดึงรายการพัสดุทั้งหมด พร้อมรองรับ Pagination และ Filter ตามสถานะ (status)
- ดึงข้อมูลรายละเอียดพัสดุตาม ID (GET /parcels/:id)
- อัปเดตสถานะพัสดุ (PATCH /parcels/:id/status)
- หากมีการจัดทำ Swagger / OpenAPI Documentation สำหรับทดสอบ API ด้วยจะพิจารณาเป็นพิเศษ

เงื่อนไขการเปลี่ยนสถานะ (Status Rules)
- ลำดับสถานะที่อนุญาต: PENDING -> PACKED -> SHIPPED -> DELIVERED
- ห้ามเปลี่ยนข้ามขั้น (เช่น PENDING ไป SHIPPED) และห้ามย้อนกลับ
- สามารถเปลี่ยนเป็น CANCELLED ได้เฉพาะตอนที่สถานะเป็น PENDING หรือ PACKED เท่านั้น (หาก SHIPPED หรือ DELIVERED แล้วห้ามยกเลิก)
- สถานะ DELIVERED และ CANCELLED ถือเป็นสถานะสุดท้าย ไม่สามารถแก้ไขสถานะได้อีก
- หากมีการส่งคำขอเปลี่ยนสถานะที่ผิดเงื่อนไข API ต้องปฏิเสธพร้อมส่งการตอบกลับและข้อความ Error ที่เหมาะสม

การใช้ Redis Cache
- นำ Redis มาใช้ทำ Caching สำหรับการดึงข้อมูลรายละเอียดพัสดุตาม ID (GET /parcels/:id)

Frontend UI
- แสดงตารางรายการพัสดุ พร้อมปุ่มเปลี่ยนหน้า (Pagination) และตัวกรองตามสถานะ
- ฟอร์มสำหรับสร้างรายการพัสดุใหม่
- ส่วนสำหรับเปลี่ยนสถานะพัสดุ
- ออกแบบการใช้งาน รวมถึงจัดการสถานะ Loading และข้อความแจ้งเตือน (Error/Success) จาก API ให้เหมาะสม (ไม่เน้นความสวยงามระดับ Production เน้นใช้งานได้จริง)

3. เงื่อนไขด้านเทคนิคและการส่งงาน
- Docker: ระบบทั้งหมด (PostgreSQL, Redis, Backend, Frontend) ต้องสามารถรันได้ด้วยคำสั่ง docker compose up (หรือ docker compose up --build) เพียงคำสั่งเดียว พร้อมแนบไฟล์ .env.example
- Unit Testing: เขียน Unit Test ฝั่ง Backend อย่างน้อย 5 เคส
- GitHub: ส่งงานผ่าน GitHub Repository (Public หรือเชิญทีมงานเข้าดูได้)
- README.md: อธิบายวิธีรันโปรเจกต์ วิธีรัน Unit Test และหมายเหตุเพิ่มเติม (หากมี)

4. นโยบายการใช้ AI
ทางทีมอนุญาตให้ใช้ AI Coding Assistant (เช่น ChatGPT, Claude, Cursor, Copilot ฯลฯ) ช่วยพัฒนาได้อย่างเต็มที่ แต่ผู้สมัครต้องเข้าใจโครงสร้างและโค้ดทุกส่วนที่ส่งมา เนื่องจากในรอบสัมภาษณ์จะมีการพูดคุยไล่ดูโค้ดและลองปรับแก้เงื่อนไขเพิ่มเติมร่วมกันค่ะ

--------------------------------------------------