"""Build a realistic teaching fixture, including a scanned final page."""
from pathlib import Path
import fitz
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
from reportlab.lib.utils import simpleSplit
from io import BytesIO

OUT = Path(__file__).parent / 'Networks_Lecture_Showcase.pdf'
raw = BytesIO()
c = canvas.Canvas(raw, pagesize=(612,792))
c.setTitle('Computer Networks | Reliable Transport')
ink = HexColor('#17334a'); blue=HexColor('#1b6c95'); gray=HexColor('#526779')

def head(n, title, subtitle):
    c.setFillColor(ink); c.rect(0,670,612,122,fill=1,stroke=0)
    c.setFillColor(white); c.setFont('Helvetica-Bold',11); c.drawString(42,752,'COMPUTER NETWORKS  /  RELIABLE TRANSPORT')
    c.setFont('Helvetica-Bold',26); c.drawString(42,710,title)
    c.setFont('Helvetica',11); c.drawString(42,687,subtitle)
    c.setFillColor(gray); c.setFont('Helvetica',10); c.drawString(42,30,'Study Suspects teaching fixture | Networks'); c.drawRightString(570,30,str(n))

def section(x,y,w,title,body):
    c.setFillColor(blue); c.setFont('Helvetica-Bold',15); c.drawString(x,y,title); y-=24
    c.setFillColor(ink); c.setFont('Helvetica',12)
    for para in body:
        for line in simpleSplit(para,'Helvetica',12,w):
            c.drawString(x,y,line); y-=17
        y-=10
    return y

head(1,'TCP connection establishment','01  /  Sequence numbers and the handshake')
section(42,630,528,'Three-way handshake',[
    'TCP uses a three-way handshake to establish a connection and synchronize the initial sequence numbers of both endpoints.',
    'A SYN consumes one sequence number even when it carries no payload. An ACK acknowledges the next sequence number expected by the receiver.',
    'If the client sends SYN with sequence number 100, the server acknowledges 101. The client then acknowledges the server SYN in the same way.'])
c.setStrokeColor(blue); c.setFillColor(ink); c.setFont('Helvetica-Bold',12); c.drawString(84,378,'Client'); c.drawRightString(520,378,'Server')
for x in [105,495]: c.line(x,360,x,175)
for y,a,b,label in [(330,105,495,'SYN, seq=100'),(270,495,105,'SYN-ACK, seq=700, ack=101'),(210,105,495,'ACK, ack=701')]:
    c.line(a,y,b,y); sign=1 if b>a else -1; c.line(b,y,b-10*sign,y+5); c.line(b,y,b-10*sign,y-5); c.setFont('Helvetica',11); c.drawCentredString(300,y+8,label)
section(42,140,528,'Check your understanding',['The acknowledgement number is not the last byte received: it is the next byte expected.']); c.showPage()
head(2,'Reliability and flow control','02  /  Two-column lecture layout')
y=section(42,625,245,'Reliable delivery', ['TCP provides ordered delivery using sequence numbers, acknowledgements and retransmission. The receiver can detect missing bytes because each byte has a sequence number.', 'A retransmission timeout triggers retransmission when an acknowledgement does not arrive in time.', 'Duplicate acknowledgements can indicate a missing segment. The sender may perform fast retransmit after three duplicate acknowledgements.'])
section(319,625,245,'Flow control',['Flow control protects the receiver from being overwhelmed. The receiver advertises a receive window that describes available buffer capacity.', 'The sender limits unacknowledged data according to the advertised receive window. A zero receive window signals that the receiver cannot currently accept additional data.', 'Congestion control protects the network rather than the receiver. These are distinct mechanisms.'])
section(42,264,528,'Worked example',['If a receiver advertises a window of 4000 bytes and 1500 bytes remain unacknowledged, up to 2500 additional bytes fit in the receive window, subject to congestion control.']); c.showPage()
head(3,'Sliding windows','03  /  Window constraints and application')
section(42,630,528,'Sender limits',['The usable sending window is limited by both the congestion window (cwnd) and the advertised receive window (rwnd). The sender cannot exceed the smaller of these two windows.', 'The amount of data in flight is the amount sent but not yet acknowledged. Available sending capacity is the effective window minus the data in flight, with a lower bound of zero.'])
rows=[('Case','cwnd','rwnd','In flight','Capacity'),('A','8000','4000','1500','2500'),('B','3000','9000','1000','2000'),('C','4000','2000','2000','0')]
for i,row in enumerate(rows):
    y=430-i*40; c.setFillColor(ink if i==0 else HexColor('#edf4f7')); c.rect(42,y-12,528,35,fill=1,stroke=0); c.setFillColor(white if i==0 else ink); c.setFont('Helvetica-Bold' if i==0 else 'Helvetica',12)
    for j,value in enumerate(row): c.drawString(54+j*105,y,value)
section(42,225,528,'Misconception to investigate',['Increasing the receive window does not always increase sending capacity. If the congestion window is smaller, it remains the binding limit.']); c.showPage()
head(4,'Congestion control','04  /  Scan-only page: OCR verification')
section(42,630,528,'Congestion window',['The congestion window limits the amount of data that can be sent into the network without acknowledgement. It is distinct from the receive window, which reflects receiver buffer availability.', 'Slow start increases the congestion window rapidly as acknowledgements arrive. Congestion avoidance grows the congestion window more conservatively.', 'A loss signal may indicate network congestion. TCP congestion control reduces the sending rate in response to congestion signals.'])
section(42,370,528,'Application question',['A receiver has plenty of buffer space, but the network experiences packet loss. Increasing the advertised receive window alone does not remove the congestion constraint. Explain why.']); c.showPage(); c.save()
with fitz.open(stream=raw.getvalue(),filetype='pdf') as original:
    final=fitz.open(); final.insert_pdf(original,from_page=0,to_page=2)
    page=final.new_page(width=612,height=792); pix=original[3].get_pixmap(matrix=fitz.Matrix(2,2),alpha=False); page.insert_image(page.rect,pixmap=pix); final.save(OUT,deflate=True); final.close()
print(OUT)
