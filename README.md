# LAB.PRINT

Panel สำหรับ Adobe Illustrator ของทีม LAB. — export ไฟล์ส่งร้านพิมพ์พร้อมใบสั่งพิมพ์ในคลิกเดียว

รองรับ Illustrator 2022 ขึ้นไป บน Windows และ macOS (ยกเว้น Illustrator แบบ native บน Windows ARM ซึ่งยังโหลด panel ภายนอกไม่ได้)

## ติดตั้ง

1. ดาวน์โหลดทั้ง repo (Code > Download ZIP) หรือไฟล์ `LAB.PRINT_vX.Y.Z.zip` แล้วแตกไฟล์
2. ปิด Illustrator
3. **Windows:** ดับเบิลคลิก `installer/install-windows.bat`
   **macOS:** คลิกขวาที่ `installer/install-mac.command` > Open (ครั้งแรก macOS จะถามยืนยัน)
4. เปิด Illustrator > `Window > Extensions > LAB.PRINT`

ตัวติดตั้งทำ 2 อย่าง: คัดลอก folder `com.lab.print` ไปไว้ใน folder extensions ของ Adobe ในบัญชีผู้ใช้
และเปิดค่า `PlayerDebugMode` ของ Adobe CEP เพื่อให้ Illustrator ยอมโหลด panel ที่ทำใช้เองในทีม (ไม่ได้ sign กับ Adobe)

## ใช้งาน

1. เปิดไฟล์งานและ **Save** ก่อน (plugin ทำงานบนสำเนาของไฟล์ที่ save แล้ว ไฟล์ต้นฉบับไม่ถูกแก้)
2. แท็บ **งาน**: ชื่องาน ลูกค้า ร้านพิมพ์ วันที่ต้องการ
3. แท็บ **แบบ**: 1 artboard = 1 แบบ กรอกรายละเอียด วัสดุ จำนวน (บันทึกเป็น preset ได้ทุกช่อง)
4. แท็บ **ไฟล์ / Bleed / ตรวจ**: เลือก format, ระยะ bleed, ดูคำเตือนเรื่องสีและรูป
5. กด **Export** แล้วเลือกที่เก็บ จะได้ folder `LAB_<ชื่องาน>_<YYMMDD>` พร้อม `00_ใบสั่งพิมพ์.pdf`

## อัปเดต

Panel เช็กเวอร์ชันใหม่จาก repo นี้ทุกครั้งที่เปิด ถ้ามีจะขึ้นป้าย `UPDATE x.y.z` มุมบน กดแล้วเลือก "อัปเดต"
(ต้องเป็น repo แบบ public เพราะ panel โหลดไฟล์ตรงจาก GitHub โดยไม่ใช้รหัสผ่าน)

### ออกเวอร์ชันใหม่ (สำหรับคนดูแล)

1. แก้โค้ดใน `src/index.src.html` หรือ `com.lab.print/host/host.jsx`
2. เพิ่มเลข `VERSION` และแก้ `NOTES` ใน `build.py`
3. `npm i @fontsource/google-sans @fontsource/google-sans-code` (ครั้งแรก) แล้ว `python3 build.py`
4. commit + push ขึ้น branch `main` — ทุกเครื่องจะเห็นป้าย update เอง

## โครงสร้าง

| ที่อยู่ | คืออะไร |
|---|---|
| `com.lab.print/` | ตัว plugin ที่ถูกติดตั้ง (index.html, host/host.jsx, CSXS/manifest.xml, version.json) |
| `src/index.src.html` | ต้นฉบับหน้า panel (build แล้วฝังฟอนต์ลงใน `com.lab.print/index.html`) |
| `com.lab.print/host/host.jsx` | คำสั่งฝั่ง Illustrator (ExtendScript) |
| `installer/` | ตัวติดตั้ง / ถอนการติดตั้ง Windows + macOS |
| `build.py`, `package.py` | build panel / แพ็ก zip สำหรับแจก |

## ข้อจำกัดที่รู้อยู่

- Bleed ใส่ให้ในไฟล์ PDF เท่านั้น (AI / EPS / SVG / JPG / TIFF ตัดที่ขอบ artboard)
- "Embed ฟอนต์": ฝังใน PDF และคัดลอกไฟล์ฟอนต์ที่หาเจอในเครื่องไว้ใน `Fonts/` ฟอนต์จาก Adobe Fonts คัดลอกไม่ได้ จะมีรายชื่อใน `Fonts/_missing-fonts.txt`
- ใบสั่งพิมพ์เป็น PDF แบบภาพ (300 ppi) เพื่อให้หน้าตาเหมือนกันทุกเครื่องโดยไม่ต้องลงฟอนต์
- JPG preview จำกัดด้านยาวไม่เกิน 4,000 px
