"""On-screen text in Thai, English, Vietnamese and Chinese.

The English sentence is the key: templates write {{ _("Manage links") }}
and Python writes tr("Link deleted."), so the source still reads as
English and a missing translation falls back to English instead of
showing a key. Placeholders are {name} style. tests/test_i18n.py fails
when a string on screen has no translation here, so adding text to a
template means adding its row below.

App names, descriptions, owners and group names are what people typed on
Manage and are never translated.
"""
from markupsafe import Markup, escape

LANGS = ("th", "en", "vi", "zh")
NAMES = {"th": "ไทย", "en": "English", "vi": "Tiếng Việt", "zh": "中文"}
DEFAULT = "en"
COOKIE = "lang"
_COLUMN = {"th": 0, "vi": 1, "zh": 2}      # position in each TEXT row


def pick(cookie_value, accept_languages=None):
    """The language to show: the picker's cookie, else the browser's."""
    if cookie_value in LANGS:
        return cookie_value
    if accept_languages is not None:
        best = accept_languages.best_match(LANGS)
        if best:
            return best
    return DEFAULT


def text(source, lang):
    """`source` in `lang`, or the English source when there is no row."""
    row = TEXT.get(source)
    if lang in _COLUMN and row:
        return row[_COLUMN[lang]]
    return source


def tr(source, lang, **values):
    """Plain-text translation, for flash messages and filters."""
    out = text(source, lang)
    return out.format(**values) if values else out


def markup(source, lang, **values):
    """For templates: the translation is escaped, and so is every value
    unless it is already Markup (a <code> or <strong> the template built)."""
    out = Markup(escape(text(source, lang)))
    return out.format(**values) if values else out


# English source -> (Thai, Vietnamese, Chinese)
TEXT = {
    # ---- top bar, footer, shared words
    "Dashboard": ("แดชบอร์ด", "Bảng điều khiển", "仪表板"),
    "Favorites": ("รายการโปรด", "Yêu thích", "收藏"),
    "Language": ("ภาษา", "Ngôn ngữ", "语言"),
    "Change": ("เปลี่ยน", "Đổi", "切换"),
    "clicks are counted by the short /go/ links": (
        "นับคลิกผ่านลิงก์สั้น /go/", "lượt nhấp được đếm qua liên kết ngắn /go/",
        "点击次数通过 /go/ 短链接统计"),
    "status from periodic health checks": (
        "สถานะจากการตรวจสอบตามรอบเวลา", "trạng thái từ kiểm tra định kỳ",
        "状态来自定期健康检查"),
    "data stays on this server.": (
        "ข้อมูลอยู่บนเซิร์ฟเวอร์นี้เท่านั้น", "dữ liệu chỉ lưu trên máy chủ này.",
        "数据只保存在本服务器。"),
    "All": ("ทั้งหมด", "Tất cả", "全部"),
    "Type": ("ประเภท", "Loại", "类型"),
    "Area": ("หมวด", "Nhóm", "分类"),   # as on the Hub
    "Stage": ("Stage", "Stage", "Stage"),   # a master term, as on the Hub
    "Other": ("อื่น ๆ", "Khác", "其他"),
    "System (transaction)": ("ระบบ (ทำรายการ)", "Hệ thống (giao dịch)", "系统（事务）"),
    "Report": ("รายงาน", "Báo cáo", "报表"),

    # ---- the Digital Hub card and its master lists (wording from the Hub)
    "Department": ("แผนก", "Bộ phận", "部门"),
    "All departments": ("ทุกแผนก", "Tất cả bộ phận", "所有部门"),
    "Description to be added by the owner.": (
        "รอเจ้าของระบบเพิ่มคำอธิบาย", "Chờ chủ hệ thống bổ sung mô tả.", "待负责人补充说明。"),
    "Proposed for other plants": (
        "เสนอให้ขยายไปโรงงานอื่น", "Đề xuất mở rộng sang nhà máy khác", "建议推广到其他工厂"),
    "Similar tool: {x}": ("ระบบที่คล้ายกัน: {x}", "Công cụ tương tự: {x}", "类似工具：{x}"),
    "Open in Hitech Platform": (
        "เปิดใน Hitech Platform", "Mở trong Hitech Platform", "在 Hitech Platform 中打开"),
    "Open system": ("เปิดระบบ", "Mở hệ thống", "打开系统"),
    "Link not listed yet. Ask the owner or the central team.": (
        "ยังไม่มีลิงก์ สอบถามเจ้าของระบบหรือทีมกลาง",
        "Chưa có liên kết. Hãy hỏi chủ hệ thống hoặc đội trung tâm.",
        "暂无链接，请咨询系统负责人或中央团队。"),
    "All sites": ("ทุกโรงงาน", "Tất cả nhà máy", "所有工厂"),
    "Overseas plants": ("โรงงานต่างประเทศ", "Nhà máy nước ngoài", "海外工厂"),
    "Planned, not registered": (
        "วางแผน ยังไม่ลงทะเบียน", "Đã lên kế hoạch, chưa đăng ký", "已计划，未登记"),
    "Local live, not handed over": (
        "ใช้งานที่โรงงาน ยังไม่ส่งมอบ", "Đang dùng tại nhà máy, chưa bàn giao", "工厂在用，未移交"),
    "Core systems": ("ระบบหลัก", "Hệ thống cốt lõi", "核心系统"),
    "Requests and support": ("คำขอและการสนับสนุน", "Yêu cầu và hỗ trợ", "需求与支持"),
    "Quality": ("คุณภาพ", "Chất lượng", "质量"),
    "Production floor": ("หน้างานผลิต", "Xưởng sản xuất", "生产现场"),
    "Planning, orders and shipment": (
        "วางแผน ออเดอร์ และการส่งมอบ", "Kế hoạch, đơn hàng và giao hàng", "计划、订单与出货"),
    "Materials and warehouse": ("วัตถุดิบและคลังสินค้า", "Nguyên liệu và kho", "物料与仓库"),
    "Machines and equipment": ("เครื่องจักรและอุปกรณ์", "Máy móc và thiết bị", "机器与设备"),
    "People and skills": ("บุคลากรและทักษะ", "Nhân sự và kỹ năng", "人员与技能"),
    "Workplace and general affairs": (
        "สถานที่ทำงานและธุรการ", "Nơi làm việc và hành chính", "办公与总务"),
    "Engineering and improvement": (
        "วิศวกรรมและการปรับปรุง", "Kỹ thuật và cải tiến", "工程与改善"),

    # ---- statuses
    "Online": ("ออนไลน์", "Trực tuyến", "在线"),
    "online": ("ออนไลน์", "trực tuyến", "在线"),
    "Down": ("ล่ม", "Ngừng hoạt động", "宕机"),
    "Waiting": ("รอตรวจ", "Đang chờ", "等待中"),

    # ---- dashboard: links band
    "Live": ("สด", "Trực tiếp", "实时"),
    "refreshes every minute": ("รีเฟรชทุกนาที", "làm mới mỗi phút", "每分钟刷新"),
    "last check {time}": ("ตรวจล่าสุด {time}", "kiểm tra lần cuối {time}", "最近检查 {time}"),
    "HI-Tech Digital Hub": ("HI-Tech Digital Hub", "HI-Tech Digital Hub", "HI-Tech Digital Hub"),   # a name: the same in every language, as on the Hub
    "No links watched yet": ("ยังไม่มีลิงก์ที่ติดตาม", "Chưa theo dõi liên kết nào", "尚未监控任何链接"),
    "All {n} apps online": ("ออนไลน์ครบทั้ง {n} ระบบ", "Cả {n} ứng dụng đều trực tuyến", "全部 {n} 个应用在线"),
    "{online} of {total} apps online": ("ออนไลน์ {online} จาก {total} ระบบ", "{online}/{total} ứng dụng trực tuyến", "{total} 个应用中 {online} 个在线"),
    "waiting for the first check": ("รอการตรวจครั้งแรก", "đang chờ lần kiểm tra đầu tiên", "等待首次检查"),
    "health checks every {n} min": ("ตรวจสุขภาพทุก {n} นาที", "kiểm tra mỗi {n} phút", "每 {n} 分钟检查一次"),

    # ---- dashboard: search, chips, groups, tiles
    "Search apps": ("ค้นหาระบบ", "Tìm ứng dụng", "搜索应用"),
    "Search apps by name, what they do, group or owner": (
        "ค้นหาด้วยชื่อ หน้าที่ของระบบ กลุ่ม หรือผู้ดูแล",
        "Tìm theo tên, chức năng, nhóm hoặc người phụ trách",
        "按名称、用途、分组或负责人搜索"),
    "Clear filters": ("ล้างตัวกรอง", "Xóa bộ lọc", "清除筛选"),
    "Filtered by:": ("กรองด้วย:", "Đang lọc theo:", "当前筛选："),
    "Groups": ("กลุ่ม", "Nhóm", "分组"),
    "Close": ("ปิด", "Đóng", "关闭"),
    "click a group to see its apps": ("คลิกกลุ่มเพื่อดูระบบในกลุ่ม", "nhấp vào một nhóm để xem ứng dụng", "点击分组查看其中的应用"),
    "App groups": ("กลุ่มระบบ", "Nhóm ứng dụng", "应用分组"),
    "{n} online": ("{n} ออนไลน์", "{n} trực tuyến", "{n} 在线"),
    "{n} down": ("ล่ม {n}", "{n} ngừng", "{n} 宕机"),
    "{n} not checked": ("ยังไม่ได้ตรวจ {n}", "{n} chưa kiểm tra", "{n} 个未检查"),
    "Not checked yet": ("ยังไม่ได้ตรวจ", "Chưa kiểm tra", "尚未检查"),
    "No link available yet": ("ยังไม่มีลิงก์", "Chưa có liên kết", "暂无链接"),
    "{n} app": ("{n} ระบบ", "{n} ứng dụng", "{n} 个应用"),
    "{n} apps": ("{n} ระบบ", "{n} ứng dụng", "{n} 个应用"),
    "down first": ("ระบบที่ล่มขึ้นก่อน", "ứng dụng ngừng hiển thị trước", "宕机的排在前面"),
    "clicks counted at /go/": ("นับคลิกที่ /go/", "lượt nhấp đếm tại /go/", "点击在 /go/ 统计"),
    "Results": ("ผลลัพธ์", "Kết quả", "结果"),
    "Results for “{q}”": ("ผลการค้นหา “{q}”", "Kết quả cho “{q}”", "“{q}”的结果"),
    "Your favorites": ("รายการโปรดของคุณ", "Mục yêu thích của bạn", "我的收藏"),
    "Favorites matching “{q}”": ("รายการโปรดที่ตรงกับ “{q}”", "Mục yêu thích khớp với “{q}”", "与“{q}”匹配的收藏"),
    "click ★ Favorites again to see all": ("คลิก ★ รายการโปรด อีกครั้งเพื่อดูทั้งหมด", "nhấp ★ Yêu thích lần nữa để xem tất cả", "再次点击 ★ 收藏 查看全部"),
    "No favorites yet. Tap the ☆ on any app to keep it here.": (
        "ยังไม่มีรายการโปรด กด ☆ ที่ระบบใดก็ได้เพื่อเก็บไว้ที่นี่",
        "Chưa có mục yêu thích. Nhấn ☆ trên ứng dụng bất kỳ để lưu vào đây.",
        "暂无收藏。点击任一应用上的 ☆ 即可收藏到这里。"),
    "No apps match “{q}”.": ("ไม่พบระบบที่ตรงกับ “{q}”", "Không có ứng dụng nào khớp với “{q}”.", "没有与“{q}”匹配的应用。"),
    "No links yet. Ask your IT team to add them.": (
        "ยังไม่มีลิงก์ โปรดติดต่อทีม IT ให้เพิ่มลิงก์",
        "Chưa có liên kết nào. Hãy nhờ đội IT thêm vào.",
        "还没有链接。请联系 IT 团队添加。"),
    "No apps match these filters.": ("ไม่พบระบบที่ตรงกับตัวกรองนี้", "Không có ứng dụng nào khớp với bộ lọc này.", "没有符合这些筛选条件的应用。"),
    "Add {name} to favorites": ("เพิ่ม {name} ในรายการโปรด", "Thêm {name} vào yêu thích", "将 {name} 加入收藏"),
    "Remove {name} from favorites": ("นำ {name} ออกจากรายการโปรด", "Bỏ {name} khỏi yêu thích", "将 {name} 移出收藏"),
    "Add to favorites": ("เพิ่มในรายการโปรด", "Thêm vào yêu thích", "加入收藏"),
    "Remove from favorites": ("นำออกจากรายการโปรด", "Bỏ khỏi yêu thích", "取消收藏"),

    # ---- How a new system gets built (wording from the Digital Hub)
    "Menu": ("เมนู", "Menu", "菜单"),
    "Apps": ("ระบบ", "Ứng dụng", "应用"),             # the sidebar's sections
    "For you": ("สำหรับคุณ", "Dành cho bạn", "与您相关"),
    "Guide": ("คู่มือ", "Hướng dẫn", "指南"),
    "Signed in as {name}": ("เข้าสู่ระบบในชื่อ {name}", "Đã đăng nhập: {name}", "当前用户：{name}"),
    "Your Systems": ("ระบบของคุณ", "Hệ thống của bạn", "您的系统"),
    "A demo list for now, the same for everyone. Later it will come from your AD account.": (
        "รายการตัวอย่างในตอนนี้ เหมือนกันสำหรับทุกคน ต่อไปจะดึงจากบัญชี AD ของคุณ",
        "Danh sách mẫu tạm thời, giống nhau cho mọi người. Sau này sẽ lấy từ tài khoản AD của bạn.",
        "目前为演示列表，所有人相同。以后将从您的 AD 账户获取。"),
    "No systems are listed yet.": ("ยังไม่มีระบบในรายการ", "Chưa có hệ thống nào trong danh sách.", "暂无系统。"),
    "How to build": ("ขั้นตอนสร้างระบบ", "Cách xây dựng", "建设流程"),
    "How a new system gets built": (
        "ระบบใหม่ถูกสร้างอย่างไร", "Một hệ thống mới được xây dựng như thế nào", "新系统的建设流程"),
    "Ideas and prototypes start at the factory. The central team builds and runs everything that goes live.": (
        "ไอเดียและต้นแบบเริ่มที่โรงงาน ทีมกลางสร้างและดูแลทุกอย่างที่ใช้งานจริง",
        "Ý tưởng và bản mẫu bắt đầu tại nhà máy. Đội trung tâm xây dựng và vận hành mọi thứ đưa vào sử dụng thật.",
        "创意和原型从工厂开始，所有正式上线的系统由中央团队开发和运维。"),
    "From request to production: four steps at the factory on test data, then handover to the central team for build and go-live.": (
        "จากคำขอถึง production: 4 ขั้นที่โรงงานด้วย test data แล้วส่งมอบให้ทีมกลางสร้างและนำขึ้นใช้งานจริง",
        "Từ yêu cầu đến production: bốn bước tại nhà máy với dữ liệu thử, sau đó bàn giao cho đội trung tâm xây dựng và đưa vào sử dụng.",
        "从需求到上线：工厂用测试数据完成四步，然后移交中央团队开发并上线。"),
    "Factory or department · test data only": (
        "โรงงาน / หน่วยงาน · test data เท่านั้น", "Nhà máy / bộ phận · chỉ dữ liệu thử", "工厂 / 部门 · 仅测试数据"),
    "Central team · live data": ("ทีมกลาง · ข้อมูลจริง", "Đội trung tâm · dữ liệu thật", "中央团队 · 真实数据"),
    "POC approved": ("ทำ POC ได้", "được làm POC", "可做 POC"),
    "screens complete": ("หน้าจอครบ", "đủ màn hình", "界面齐全"),
    "key user signs off": ("key user ลงชื่อ", "key user ký", "关键用户签字"),
    "pack accepted": ("รับ Handover Pack", "nhận Handover Pack", "接收移交包"),
    "UAT passed": ("UAT ผ่าน", "UAT đạt", "UAT 通过"),
    "Already exists: use it": ("มีอยู่แล้ว: ใช้ของเดิม", "Đã có: dùng luôn", "已有：直接使用"),
    "Planned: join as pilot": ("อยู่ในแผน: ร่วมเป็น pilot", "Đã có kế hoạch: tham gia pilot", "已计划：参与试点"),
    "Search this hub and Basic Memory first, then send a request in the Task Tracker. The central team replies: it exists, it is planned, or go ahead with a POC.": (
        "ค้นใน Hub และ Basic Memory ก่อน แล้วเปิดคำขอใน Task Tracker ทีมกลางตอบว่า มีอยู่แล้ว อยู่ในแผน หรือทำ POC ได้",
        "Tìm trong Hub và Basic Memory trước, sau đó gửi yêu cầu trong Task Tracker. Đội trung tâm trả lời: đã có, đã lên kế hoạch, hoặc được làm POC.",
        "先在 Hub 和 Basic Memory 中查找，再在 Task Tracker 提交需求。中央团队答复：已有、已在计划中，或可以做 POC。"),
    "Build the screens with test data only, using the standard field names, texts and styles. No connection to live Wisdom or AX data.": (
        "สร้างหน้าจอด้วย test data เท่านั้น ใช้ชื่อ field ข้อความ และสไตล์ตามมาตรฐาน ห้ามเชื่อมข้อมูลจริงของ Wisdom หรือ AX",
        "Xây dựng màn hình chỉ với dữ liệu thử, dùng tên field, văn bản và giao diện theo chuẩn. Không kết nối dữ liệu thật của Wisdom hay AX.",
        "仅用测试数据搭建界面，使用标准字段名、文字和样式，不连接 Wisdom 或 AX 的真实数据。"),
    "Every screen works end to end with test data, the test cases pass and the key user signs off.": (
        "ทุกหน้าจอใช้งานได้ครบด้วย test data, test case ผ่าน และ key user ลงชื่อรับ",
        "Mọi màn hình chạy trọn vẹn với dữ liệu thử, các test case đạt và key user ký xác nhận.",
        "所有界面用测试数据完整可用，测试用例通过，关键用户签字确认。"),
    "Pass the Handover Pack to the central team: working POC, screen list, data dictionary, rules, four-language texts, test results, scope and links.": (
        "ส่ง Handover Pack ให้ทีมกลาง: POC, รายการหน้าจอ, data dictionary, กฎธุรกิจ, ข้อความ 4 ภาษา, ผลทดสอบ, ขอบเขต และลิงก์",
        "Chuyển Handover Pack cho đội trung tâm: POC, danh sách màn hình, data dictionary, quy tắc, văn bản 4 ngôn ngữ, kết quả kiểm thử, phạm vi và liên kết.",
        "向中央团队移交 Handover Pack：POC、界面清单、数据字典、业务规则、四种语言文本、测试结果、范围和链接。"),
    "The central team rebuilds it to the development standard, then runs system and user testing.": (
        "ทีมกลางสร้างใหม่ตามมาตรฐานการพัฒนา แล้วทดสอบระบบและทดสอบกับผู้ใช้",
        "Đội trung tâm xây dựng lại theo chuẩn phát triển, sau đó kiểm thử hệ thống và kiểm thử người dùng.",
        "中央团队按开发标准重建，并进行系统测试和用户测试。"),
    "It goes live with real data, the POC is switched off, and it is listed here and supported through the IT Service Desk.": (
        "ใช้งานจริงด้วยข้อมูลจริง ปิด POC ขึ้นทะเบียนที่นี่ และดูแลผ่าน IT Service Desk",
        "Đưa vào sử dụng với dữ liệu thật, tắt POC, đăng ký tại đây và được hỗ trợ qua IT Service Desk.",
        "使用真实数据上线，关闭 POC，在此登记，并通过 IT Service Desk 提供支持。"),
    "Requester and central team": ("ผู้ขอและทีมกลาง", "Người yêu cầu và đội trung tâm", "需求人和中央团队"),
    "Your site": ("โรงงานของคุณ", "Nhà máy của bạn", "您的工厂"),
    "Your site with its key users": ("โรงงานและ key user", "Nhà máy và key user", "工厂及关键用户"),
    "Your site to central": ("โรงงานส่งให้ทีมกลาง", "Nhà máy chuyển cho trung tâm", "工厂移交中央"),
    "Central team": ("ทีมกลาง", "Đội trung tâm", "中央团队"),

    # ---- Requests related to you (wording from the Digital Hub)
    "Requests related to you": ("คำขอที่เกี่ยวข้องกับคุณ", "Yêu cầu liên quan đến bạn", "与您相关的需求"),
    "Task progress is a snapshot from 4 Dec 2026, not live.": (
        "ความคืบหน้าของงานเป็นข้อมูล ณ วันที่ 4 ธ.ค. 2026 ไม่ใช่ข้อมูลสด",
        "Tiến độ công việc là dữ liệu chụp ngày 4/12/2026, không phải trực tiếp.",
        "任务进度为 2026 年 12 月 4 日的快照，并非实时数据。"),
    "Task Tracker snapshot, 4 Dec 2026": (
        "ข้อมูลจาก Task Tracker ณ 4 ธ.ค. 2026", "Dữ liệu Task Tracker ngày 4/12/2026", "Task Tracker 快照（2026-12-04）"),
    "Scope of work": ("ขอบเขตงาน", "Phạm vi công việc", "工作范围"),
    "Your name on requests (optional)": (
        "ชื่อของคุณในคำขอ (ไม่บังคับ)", "Tên của bạn trên yêu cầu (không bắt buộc)", "您在需求单上的姓名（选填）"),
    "Show": ("แสดง", "Hiển thị", "显示"),
    "{n} need your input": ("{n} รายการต้องการข้อมูลจากคุณ", "{n} cần bạn phản hồi", "{n} 项需要您处理"),
    "{n} may need your input": ("{n} รายการอาจต้องการข้อมูลจากคุณ", "{n} có thể cần bạn phản hồi", "{n} 项可能需要您处理"),
    "{n} with the central team": ("{n} รายการอยู่ที่ทีมกลาง", "{n} đang ở đội trung tâm", "{n} 项由中央团队处理"),
    "Your input needed": ("ต้องการข้อมูลจากคุณ", "Cần bạn phản hồi", "需要您处理"),
    "May need your input": ("อาจต้องการข้อมูลจากคุณ", "Có thể cần bạn phản hồi", "可能需要您处理"),
    "No action for you": ("คุณไม่ต้องทำอะไร", "Bạn không cần làm gì", "无需您操作"),
    "asked by {x}": ("ขอโดย {x}", "yêu cầu bởi {x}", "提出人 {x}"),
    "Show all {n} requests": ("แสดงทั้งหมด {n} คำขอ", "Hiển thị tất cả {n} yêu cầu", "显示全部 {n} 项需求"),
    "Show fewer": ("แสดงน้อยลง", "Thu gọn", "收起"),
    "No open requests for {fn} in the snapshot. Add your name above to see requests you raised yourself.": (
        "ไม่มีคำขอที่เปิดอยู่ของ {fn} ในข้อมูลชุดนี้ ใส่ชื่อของคุณด้านบนเพื่อดูคำขอที่คุณเปิดเอง",
        "Không có yêu cầu đang mở của {fn} trong dữ liệu này. Nhập tên của bạn ở trên để xem yêu cầu do bạn tạo.",
        "快照中没有 {fn} 的未完成需求。请在上方填写姓名以查看您提出的需求。"),
    "How the flag is set: Test Success means it is your turn to test and confirm. Wait Summary means the requirement is not confirmed yet, so the team may be waiting for you. Everything else is with the Wisdom team. Titles are shortened and translated from the tracker.": (
        "วิธีตั้งธง: Test Success คือถึงตาคุณทดสอบและยืนยัน · Wait Summary คือ requirement ยังไม่ยืนยัน ทีมอาจกำลังรอคุณ · สถานะอื่นอยู่ที่ทีม Wisdom ชื่องานถูกย่อและแปลจาก Task Tracker",
        "Cách gắn cờ: Test Success nghĩa là đến lượt bạn kiểm thử và xác nhận. Wait Summary nghĩa là yêu cầu chưa được xác nhận, đội có thể đang chờ bạn. Các trạng thái khác do đội Wisdom xử lý. Tiêu đề được rút gọn và dịch từ Task Tracker.",
        "标记规则：Test Success 表示轮到您测试并确认；Wait Summary 表示需求尚未确认，团队可能在等您；其余状态由 Wisdom 团队处理。标题为 Task Tracker 内容的缩写和翻译。"),
    "The requirement is not confirmed yet. Check with the Wisdom team whether they are waiting for you.": (
        "requirement ยังไม่ยืนยัน สอบถามทีม Wisdom ว่ากำลังรอคุณอยู่หรือไม่",
        "Yêu cầu chưa được xác nhận. Hãy hỏi đội Wisdom xem họ có đang chờ bạn không.",
        "需求尚未确认，请向 Wisdom 团队确认是否在等您。"),
    "Queued for a programmer. Nothing needed from you.": (
        "รอคิวโปรแกรมเมอร์ คุณไม่ต้องทำอะไร", "Đang chờ lập trình viên. Bạn không cần làm gì.", "等待程序员排期，无需您操作。"),
    "Being developed. Nothing needed from you.": (
        "กำลังพัฒนา คุณไม่ต้องทำอะไร", "Đang phát triển. Bạn không cần làm gì.", "开发中，无需您操作。"),
    "Waiting for the Wisdom team to test. Nothing needed from you.": (
        "รอทีม Wisdom ทดสอบ คุณไม่ต้องทำอะไร", "Chờ đội Wisdom kiểm thử. Bạn không cần làm gì.", "等待 Wisdom 团队测试，无需您操作。"),
    "The Wisdom team is testing. Nothing needed from you.": (
        "ทีม Wisdom กำลังทดสอบ คุณไม่ต้องทำอะไร", "Đội Wisdom đang kiểm thử. Bạn không cần làm gì.", "Wisdom 团队正在测试，无需您操作。"),
    "Team testing passed. Your turn to test and confirm.": (
        "ทีมทดสอบผ่านแล้ว ถึงตาคุณทดสอบและยืนยัน", "Đội đã kiểm thử xong. Đến lượt bạn kiểm thử và xác nhận.", "团队测试已通过，轮到您测试并确认。"),
    "Requirement": ("Requirement", "Yêu cầu", "需求"),
    "Queued": ("รอคิว", "Chờ", "排队"),
    "Develop": ("พัฒนา", "Phát triển", "开发"),
    "Test": ("ทดสอบ", "Kiểm thử", "测试"),

    # ---- missing short link
    "Link not found": ("ไม่พบลิงก์", "Không tìm thấy liên kết", "找不到链接"),
    "This short link doesn't exist (it may have been deleted).": (
        "ไม่มีลิงก์สั้นนี้ (อาจถูกลบไปแล้ว)", "Liên kết ngắn này không tồn tại (có thể đã bị xóa).", "该短链接不存在（可能已被删除）。"),
    "Ask your IT team for the current link.": ("สอบถามลิงก์ปัจจุบันจากทีม IT", "Hãy hỏi đội IT để lấy liên kết hiện tại.", "请向 IT 团队索取当前链接。"),
}
