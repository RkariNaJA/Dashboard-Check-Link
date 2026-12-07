"""Requests in the Task Tracker, for the "Requests related to you" page.

MOCK DATA: a snapshot copied from the Hi-Tech Digital Hub (4 Dec 2026).
Later this module will read the Task Tracker itself; requests_for() and
the task fields below are the shape the rest of the app relies on, so
only this file needs to change then.
"""

# Department code in the tracker -> (dashboard department code, name).
DEPT = {"P": ("prod", "Production"), "M": ("mer", "Merchandise"),
        "B": ("b2b", "B2B"), "U": ("pur", "Purchase"), "O": ("pom", "POM"),
        "R": ("smp", "Sample Room"), "H": ("hr", "HR")}

# Status code -> (tracker label, progress step 0-3, who holds it).
#   step: 0 Requirement, 1 Queued, 2 Develop, 3 Test
#   flag: need = your input is needed, maybe = may be, none = central team
STATUS = {"S": ("Wait Summary", 0, "maybe"), "Q": ("Wait Develop", 1, "none"),
          "D": ("On Develop", 2, "none"), "T": ("Wait Test", 3, "none"),
          "G": ("On Testing", 3, "none"), "U": ("Test Success", 3, "need")}

FLAG_ORDER = {"need": 0, "maybe": 1, "none": 2}

# id | department | title (shortened and translated) | requester | status
_RAW = [
    "522|P|Alert in carton tracking, Wisdom V2 (5, 3 and 1 days before carton close)|K.Soun|S",
    "521|P|Adjust logic: group MU cut from FastReact plan|K.Soun|Q",
    "520|B|Install SQL Server 2025 on all servers|Num|S",
    "519|B|Line Loading Dashboard: add note action|K.Soun|Q",
    "516|M|Order demand pull: pull data to ship||S",
    "510|B|Line Loading Dashboard: new cutting tab|K.Soun|T",
    "509|P|Scan into SMK: show bundle count for divert cases (HIT 91)|K.Soun|T",
    "508|P|FG heat transfer: import form accepts plus/minus offset|Ton|T",
    "507|P|Scan barcode into carton: divert case by customer PO|Ton|T",
    "506|B|Cutting part note config web for Hyper Active Dashboard||T",
    "505|B|Dashboard: ageing orders|Ton|T",
    "504|B|Kanban tracking in production|Beam|T",
    "503|B|Sewing Line Dashboard: efficiency and output by hour|K.Soun|T",
    "502|M|Wisdom V2 order tracking WIP: add raw material||T",
    "501|B|Line Loading Dashboard: supermarket tab|K.Soun|T",
    "500|B|Hyper Active Dashboard: on-hand tracking|K.Soun|T",
    "499|M|Import order: create pattern request automatically||Q",
    "498|U|Material consolidation: show job detail by PO||Q",
    "497||Install SQL 2025, clean data and replicate||Q",
    "366|O|Import Excel forecast, non-Nike||Q",
    "355|R|Sample room incentive calculation (rate config)||G",
    "351|H|Lock dummy line assignment across branches||D",
    "348|U|Allowance from Optiplan import, split by heat and press parts||G",
    "347|M|BOM: tick press / heat for Optiplan allowance||U",
    "340|U|Sourcing and consolidate: block sourcing of embroidery thread||Q",
    "317|P|Carton outline tracking page||U",
    "310|M|Order management: BOM shown by job only||T",
    "287|M|Cannot add a colour that is in inventory colour but not in the item||T",
    "284|R|Pattern update status tracking||Q",
    "283|O|Web import DPOM compare in Wisdom||Q",
    "280|O|Import order Excel non-Nike: keep booking no. for customer PO|เบียร์|S",
    "276|O|VSM: import PPR, compare buy-ready state||S",
    "275|M|BOM automate: add silk colour||Q",
    "274|R|VSM: pattern tracking||S",
    "273|M|VSM: buy-ready status||S",
    "272|M|VSM: import file cap||S",
    "271|O|VSM: auto email after order import, per department||S",
    "265|M|Re-calculate MRP: require remark||Q",
    "264|O|Compare PPR data with Wisdom for GAC date||S",
    "263|O|Import Excel PPR||S",
    "258|O|Critical compare: PR vs BOM automate item||S",
    "254|O|Import Excel: add order quantity, auto-calculate MRP||S",
    "247|P|List Request To Cut, real time||T",
    "243|P|Repair request: final||T",
    "242|P|Repair request: end of line||T",
    "241|P|Repair request: new||T",
    "216|M|Combine sub-job by multi sub-job||S",
    "215|M|Divert sub-job by multi sub-job||S",
    "214|M|Cancel sub-job by multi sub-job||S",
    "208|P|MU: adjust tracking page||T",
    "187|U|AX raw material requisition: slow load and save||Q",
    "180|P|Scan in carton: check customer after PO change on bundle||Q",
    "178|P|Change customer PO on bundle from divert, with cancel log||G",
    "171|P|Tracking: add supermarket scan location||T",
    "170|P|LCD Kanban: supermarket scan||T",
    "168|P|Inter-branch cut, sew, pack subcontract: data check||Q",
    "167|P|Inter-branch subcontract: bundle scan at supermarket, line and pack||Q",
    "166|P|Inter-branch subcontract: send and receive scan||D",
    "165|P|API between HIT and Shapeshifter||D",
    "164|B|UPS API shipping interface||T",
    "161|M|Calculation for non-Nike cases||S",
    "149|P|QC end line: stop process by fabric / accessory batch||S",
    "148|P|Match fabric / accessory batch to bundle||S",
    "147|R|Sample job checklist confirm||S",
    "144|U|Material consolidation: show job QC||Q",
    "140|M|Efficiency, Vietnam||S",
    "138|M|Warning: MRP not calculated, PO not opened||S",
    "134|P|Stock printing (BOM, PO import, auto issue)||S",
    "133|M|Bag and carton fitting module with branch confirmation||S",
    "132|M|Colour by size group||S",
    "131|M|Divert style after sew and pack||S",
    "130|M|Carton consumption calculation sent to BOM for purchasing||S",
    "129|M|Sub-order cancel: show cancelled and actual export quantity||S",
    "128|M|Copy BOM: choose items, part, colourway and size||S",
    "127|M|Fabric repeat calculation, NBA Practice||S",
    "125|M|Item selection: bring component translation automatically||S",
    "124|M|Jump from an item to colour / size creation||S",
    "123|M|Highlight rows with zero consumption||S",
    "122|M|Add a reason when re-calculating, for KPI||S",
    "121|M|Component edit across parts: warn on translation mismatch||S",
    "120|M|BOM listing: highlight rows with updated width, unit or supplier||S",
    "119|M|Set type changed by accident (dropdown scroll)||S",
    "117|M|BOM listing work page adjustments||S",
    "116|M|Item check screen: BOM Develop vs MRP||S",
    "115|M|Module: import material colourway||S",
    "114|M|Garment test quantity exceeds actual QC use||S",
    "113|M|Pack quantity: copy data, including divert||S",
    "110|M|Sub-job: add zone, country, province, plant, AFS, gender||S",
    "109|M|BOM job fixed by version, interchange issues||S",
    "108|R|Pattern request: mail notification by team||G",
    "107|H|PND 1 Kor export in Excel for Revenue Department upload||S",
    "106|H|Incentive calculation for other employee types||S",
    "104|H|Incentive: check permanent transfer history||S",
    "103|R|Pattern request: upload file and calculate process||G",
    "102|H|Employee record: organisation chart tab improvements||S",
    "101|H|Annual leave payout vs leave still bookable in the next period||S",
    "99|H|Incentive for small lot and non-sewing staff||S",
    "98|R|Pattern request: tracking and status update||G",
    "97|H|Record 2-year and 4-year MOU dates for renewal||S",
    "95|R|Pattern request: manual order create||G",
    "94|H|Incentive bonus using 5S, Lean, metal check and rework data||S",
    "91|M|Item check screen: BOM Develop vs MRP (earlier request)||S",
    "90|M|Interchange chart on BOM listing||S",
    "89|M|Part names in English (asked by Vietnam)||S",
    "88|M|Carton calculation linked to BOM listing and factory order||S",
    "87|R|Pattern request: manual request form||G",
    "86|P|QA embellishment, internal||S",
    "85|P|Sewing employee skill||S",
    "77|U|Vendor download EDI, Trimco||S",
    "64|M|Import Excel: update plant, province, country for order||S",
    "59|H|Incentive: semi, heat, small lot (Vietnam)||S",
    "57|H|Incentive: cutting, milk run, marker, fabric stock||S",
    "52|O|Import garment test Excel, non-Nike||S",
    "51|M|Auto interchange chart||S",
    "37|M|Import BOM PDF, Fanatics||S",
    "34|O|Auto create order: SPA, GGP, QPP, QRS||S",
    "32|H|HR: wage, social security and tax calculation errors||S",
    "28|U|Purchase: add an item in several sizes at once||S",
    "20|U|Interface PO to AX||S",
    "19|H|HR Cambodia: leave statistics||S",
    "15|U|Auto reserve material||S",
    "13|U|PO PDF for pad print items: style and colour, round up quantity||S",
    "12|O|Import Excel divert||S",
    "9|M|CPSIA test||S",
    "8|M|Import BOM component||S",
    "2|U|DHL phase 2: surcharge||S",
    "1|U|DHL phase 3: HIT add plan group booking||S",
]


def _task(line):
    task_id, dept, title, requester, status = line.split("|")
    dept_code, dept_name = DEPT.get(dept, ("", ""))
    label, step, flag = STATUS[status]
    return {"id": int(task_id), "dept": dept_code, "dept_name": dept_name,
            "title": title, "requester": requester, "status": status,
            "status_label": label, "step": step, "flag": flag}


TASKS = [_task(line) for line in _RAW]


def requests_for(dept, name=""):
    """Requests of `dept` (a dashboard department code) or raised by
    someone whose name contains `name`, most urgent first: yours to act
    on, then maybe yours, then the central team's; within each, the
    furthest along first, then the newest."""
    wanted = name.strip().lower()
    hits = [t for t in TASKS
            if (t["dept"] and t["dept"] == dept)
            or (wanted and wanted in t["requester"].lower())]
    return sorted(hits, key=lambda t: (FLAG_ORDER[t["flag"]], -t["step"], -t["id"]))


def count_flags(tasks):
    counts = {"need": 0, "maybe": 0, "none": 0}
    for t in tasks:
        counts[t["flag"]] += 1
    return counts
