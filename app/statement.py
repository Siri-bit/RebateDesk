from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas
from .ledger import money


def statement(s):
    buf = BytesIO()
    page = Canvas(buf, pagesize=A4)
    page.setTitle(f"RebateDesk | {s['name']} | Q4 2026")
    page.setAuthor("RebateDesk")
    ink, green, gray = "#163838", "#007760", "#54696B"

    def label(x,y,txt,size=11,color=ink,bold=False,right=False):
        page.setFillColor(color)
        page.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        (page.drawRightString if right else page.drawString)(x,y,txt)

    def line(y):
        page.setStrokeColor("#D2DFDC")
        page.line(42,y,553,y)

    def amt(n):
        return money(n,"")

    label(42,785,"RebateDesk",17,green,True)
    label(553,785,"DEMO   /   Q4 2026",10,gray,True,True)
    line(767)
    label(42,721,"Rebate achievement statement",25,ink,True)
    label(42,691,s["name"],14,ink,True)
    label(553,691,"1 Oct - 25 Dec 2026",11,gray,False,True)
    page.setFillColor("#E6F6EF")
    page.roundRect(42,558,511,100,12,fill=1,stroke=0)
    for x,title,value in [(59,"Net purchases",amt(s["net"])),(237,"Tier and rate",f"{s['tier']}   {s['rate']}%"),(390,"Estimated rebate",amt(s["rebate"]))]:
        label(x,623,title,10,gray)
        label(x,589,value,18,green,True)
    label(42,520,"Transactions",15,ink,True)
    label(553,520,"All amounts in INR",10,gray,False,True)
    for x,name in [(42,"Date"),(176,"Reference"),(320,"Type"),(553,"Amount")]:
        label(x,490,name,10,gray,True,x==553)
    line(478)
    for i,e in enumerate(s["entries"]):
        y=455-26*i
        label(42,y,e["posted"])
        label(176,y,e["ref"])
        label(320,y,"Invoice" if e["paise"]>0 else "Refund")
        label(553,y,amt(e["paise"]),right=True)
    line(329)
    label(42,302,"Net purchases",11,ink,True)
    label(553,302,f"{amt(s['gross'])} - {amt(s['refunds'])} = {amt(s['net'])}",12,ink,True,True)
    label(42,275,"Estimated rebate",11,green,True)
    label(553,275,f"{amt(s['net'])} x {s['rate']}% = {amt(s['rebate'])}",12,green,True,True)
    label(42,220,"Tier progress",13,ink,True)
    nxt=s["next"]
    msg=f"{amt(nxt['gap'])} more in net purchases to reach {nxt['tier']} at {nxt['rate']}%." if nxt else "Gold is the highest available tier."
    label(42,198,msg)
    label(42,157,"Settlement",13,ink,True)
    label(42,135,"Q4 is open until 31 Dec 2026. The final rebate may change before settlement.")
    label(42,114,f"Q3: {s['prior_status']}. {s['prior_reference']}.")
    line(83)
    label(42,60,"Fictional sample data. This estimate is not a credit note or a payment.",10,gray)
    label(553,60,"1 / 1",10,gray,False,True)
    page.showPage()
    page.save()
    return buf.getvalue()
