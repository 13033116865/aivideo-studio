"""本地演示仅准备请求对象，不发送请求。文本参数也只接受短英文词组。"""
import re,sys,socket
import requests

def 禁发(event,args):
    if event in ("socket.connect","socket.getaddrinfo","socket.sendto"):
        raise PermissionError("演示不允许联网")
sys.addaudithook(禁发)

def 演示(词):
    if not re.fullmatch("[A-Za-z]{1,7} [A-Za-z]{1,7}",词):
        raise ValueError("示例只接受两个短英文单词")
    参 = {"q": 词, "page": 2}
    申请 = requests.Request("GET", "https://example.invalid/find", params=参)
    就绪 = 申请.prepare()
    print(type(就绪).__name__)
    print(就绪.method, 就绪.path_url)
if __name__=="__main__":演示(sys.argv[1])
