#!/usr/bin/env python3 -u
"""
从微信公众号文章下载70张水处理工艺流程GIF图到原图/目录
"""
import os, requests, time
from pathlib import Path

BASE_DIR = Path(__file__).parent
RAW_DIR = BASE_DIR / "原图"
RAW_DIR.mkdir(exist_ok=True)

NAMES = [
    "AO工艺",                    # 1
    "DE型氧化沟",                 # 2
    "T型氧化沟",                  # 3
    "UASB",                      # 4
    "比组测定",                   # 5
    "部分溶气气浮",               # 6
    "臭氧消毒流程",               # 7
    "除磷工艺",                   # 8
    "传统活性污泥法脱氮工艺",      # 9
    "单级萃取",                   # 10
    "二相生物流化床",             # 11
    "反应区与三相分离器设计",      # 12
    "高温加压热处理",             # 13
    "高温加压热处理1",            # 14
    "高温加压热处理2",            # 15
    "过滤原理",                   # 16
    "回转干燥器",                 # 17
    "混合堆肥",                   # 18
    "混流泵",                     # 19
    "机械搅拌设备",               # 20
    "加压溶气气浮",               # 21
    "渐减曝气法",                 # 22
    "阶段曝气法",                 # 23
    "接触氧化池基本构造图",        # 24
    "晶核的生成",                 # 25
    "晶体的长大",                 # 26
    "矩形气浮",                   # 27
    "快速渗透",                   # 28
    "立式多端焚烧炉",             # 29
    "连续式中立浓缩",             # 30
    "两级生物脱氮",               # 31
    "流化床焚烧炉",               # 32
    "逆流回转焚烧炉",             # 33
    "逆流加料蒸发",               # 34
    "平流加料蒸发",               # 35
    "曝气生物滤池",               # 36
    "气流动力流化床",             # 37
    "全溶气气浮",                 # 38
    "三相生物流化床",             # 39
    "射流式空气扩散",             # 40
    "生物滤池",                   # 41
    "生物吸附法",                 # 42
    "生物转盘",                   # 43
    "生物转盘二级处理",           # 44
    "湿式燃烧工艺",               # 45
    "水力循环搅拌",               # 46
    "水下空气扩散装置",           # 47
    "顺流加料蒸发流程",           # 48
    "脱氮除磷",                   # 49
    "完全混合法",                 # 50
    "污泥堆肥",                   # 51
    "污泥高温干馏裂解",           # 52
    "污泥水分",                   # 53
    "污泥最终处置利用",           # 54
    "污水处理厂流程",             # 55
    "压滤机",                     # 56
    "延时曝气法",                 # 57
    "厌氧接触法",                 # 58
    "厌氧塘",                     # 59
    "氧化沟",                     # 60
    "氧化渠的布置",               # 61
    "液氯消毒工艺",               # 62
    "圆形气浮池",                 # 63
    "沼气发电热量回收",           # 64
    "沼气搅拌消化池",             # 65
    "转鼓真空过滤机工艺",         # 66
    "转鼓真空过滤机",             # 67
    "带式干燥器",                 # 68
    "电渗折装置",                 # 69
    "隔泵膜",                     # 70
]

URLS = [
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFApsLX0qzbZqu1sfbDE6iaEosNf2CWrEjDw6OZXNJKNz1eQicO5D6Sm9Ng/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAdh0WdHhCuTr5vDZNuIiclwqKsSmct26LFYO8SKD96JAGXAKH4SxSs9g/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAPudcxElL4xFmuO07K7OmZOvVmyMT7ry3qUibLo0DiaoPWKE7eicvnT2IA/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAuJXz9reYA61cNoQxibZ1JmJJSBOEiadwwD308XLSWr2c5syx2CtjwrTw/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAaz3iapJo0eBHTdFYLXFticDppwAYMSrDEic0hcYwWmaJialf2viaZ3gAo7Q/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFA5mzmQavedlOeiaeK4xnSibge8BzgnLwk4hIqsMPKhh6vph5gTeEKrk7A/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAXzsoLaNIVGEQ9q7aVhzrS1NbUdBcJY2kpIU1icIhsHptt2USQblPeMA/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAA03icWLrD9Ze0vdW0iadArmFOh7kMVlSzCEhYxJ46dib3QoOEIRXDW4Ww/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFACkSwmiatVcLLDF9ZF8VXGCJa6keibBou4EuK18OTEgTqwNy81zQkz9rw/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFATyxmECepwgamyDibhiao8XvvlRqq1cLygianQcquMEib7ia68icg45sCCGnw/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAibYMyKWhDJUSxlSGza3jfoMtoUwMSDVwF8bibia3Egibxu6UMgKKtq3YhA/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAx83lF0wu5GIBPjrgVgpAIVQqQgMk3d9ug49ZJ8GZgLZib1JVaWNbOrQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAIL0Aa3Rr7HdJjqMMRCqqxXgVbQ1puuMBibZqjHuObpqgWwZ5mlgsKGw/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFA2wKpJoaibsCs9CeAOViaCyib6PCBXjgPIkcnlpWqnFpNkO86bHPbphVXw/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAXwAVeG8I5doaegH5TTcUh9EM38cuYbgQojSdBlM0mUUVC0ttz84h9Q/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAD8P7bOUrJjFhw2YVzUfThPn9SSjMZEFe9SPEm4B4EmLXNWISoB5Hvg/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAqMYtvXpHibOGBPjevUrluicHIxQ0Nygr41UUOL9iaxaFpJdcZcBk2qpjg/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFABWTpwfibLppVFYOWRhQBZBl5RDn4uJg5AN9Uvia14LSicUPoMMUicZHt0w/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAV3iapabF1YnbwzdeXoafUL10zaTfOxVAma2ZylGsOAE1icfYOsb9FFiaA/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAgJBb3mAfDvoicfQhTnoKatF2Wc5gDJibiaGV5Q9ZmJwGIA2wsf6nRjIuQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAaqUIewUrtzeck0vJDAfM94mLmjbPbhfILYb68C8ibDO6sIP9yB6C4QQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFASdVOiaEE9RVtibqjPepyGO9Hb0JhgsicRSaSqVyicdzR1E0ViavZ6tPKicBA/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAfePCtSibYEfmy3t60Z6xyvkiaOBoY0JZFFMn2ib2B1SuNbYBia0cUf8wDg/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAXrD7r7M9cd2FlyTib9vdJqWiccu8Fs5M4KwMFKYicG1Abz5dtUdjagxLg/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFA4Ij7uqq2aruktrYBqSkwnywibjGhB03HkaNThtvdMsGse5GibmoUjmew/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFANLqGZXrLd4PiaHS84Euv9fy3FgicL2lUAVacJz6Kk2Ky4BXYHzoEmIew/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAsNmzZUYpoAC5SJ2WwDzNuqjdCSRMdAXRETwkdtM3zyT055l6QsGEHA/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAoQJnBjyegtBHazvMW1d4dtLXwKiaStwickvFXtdgicrryOhYN2HbEmiaicQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAlse1IINFxrlfCPLls0GPTK5ibBXkz6TpdvcwjDBiasy6svsxsJy3gp1w/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAREM7ewgBu9DXtVSNVlJpTSKRTDW6IMcurzoj4pbkibfe94iaoT9jEWuA/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFA2y0DvibWZ29ia2bmfKkm2RC8v2DVQdC4NL57bWwYgDkqqKcFic8nRmruQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAL1Jia2PTz2icYibzaUAPNXoMJIgGL5u1m8iae2rmOVEqk1ia6zRibMbaqpyg/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFALMT4MHKdaNwqtyfp18EL5UQ54NJbXHgfoVxrGSHL1J70xiacUg39fBg/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFA1usdQhic30unrccodSP1PriaSHOlwPIibKFYSZkeqjoRIMCK0rA4cmfCQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAib26AArN8IGZzyGYH7geExRvicNr9PVtQoQicHlvrgE1KzJ7SXRMHrJiaw/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAstcNPGO19JLg0tGh1Hzd057KtKG5HRlfNpdkkC9U2dyWPGJ2oVFd3w/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAnW7jMLGkXibpLkBzibxakerDgiaBmuYzQIbdO7iaibiaz48k9ulmrPe20c6A/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAaQLmibtRenMUEwFicKZNLnbsqUAJrl7rj15znbfwKlx4r2QU8qYLyDJw/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAqy3zSDHumU8veO51Wx7Q6CfyH5ksJNspH3mSsDNZPQQiaKp3oOknGDw/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAMm1nXkTicdWBr389eT2LEoUictpQwCCtLCh54aPPzHcOXNgxV6AJ4ykQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAFZXtjYf76s4jRxTFPnVSs86Picj1MnLlnr6dVDBMic2pZG4d55gC210w/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAbpeAOQhTAX5FUyJibqbwITXPJa0oznOyxZRHEZkYP6ZxQS4QADOvUtQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAyhEpcmIGUrjhTcOuz1Nam9KV94grPVlLROyy5Hia1lPU1FvKNYTGXkg/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAdNC1UVoGZHwt8ISMVCRQowFge7veNMxGUt4N7kOhhrlx30IYqRl2ow/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAB9GuzYMuMkhNvoiaaRRHU3S5PGMhMPnLcPXQlRMURSx1zjeBOAmFgAQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAywTpk4GWV7yJ8edib54j0bqhwXCBFOc9prVviahmk0M7YJMibghPgiaSbg/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFACGvpyBMTlvzK9epyq15JItVmP6hBSHoFibvVkygqMBibkORnxoB9byqQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFALhATyjBjt9k9OQjfDAf0jrq0nHD47vSahZtW6coQ0hXfQQdle9v5xQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAPxQ8L9lVHFWAiaNaL3k8YppQM4qqG60HrFa74PvYia2Y9mibTOQCekfyw/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAicEicgXcY0KygETOYFVEFPP3u0hMms2CyJzicqhxF3gJRb43JiaEMBzib2g/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFA1fOajEBU7nOLyd8micNxRlaG3R0LM7JjYibzawh9ickxMOZqCh7rd3LXQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAhjlCOkRgqbMD60VnBn5hicwLAiatU3QLwvZbkZ0u9y8mftKVzgwQZXmQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFASaYwbTbnW7ZtHfiaLP0iczk0eaIOagERmrO1gjsLJwq0oT5N4lIukskA/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFArI9PR487tB7A13kIM3ibcTnUERYk977CRGSQNribhJL9icBcTo1hkmNwQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAvoEO8MkqictdTXhwum5Kb6nsiagVaafdyjicmZZz6t3me4kzU4enSKGYQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAjJdStXmEfOdvS0XNxWZxicSlKicXU8H3KVKOTnRGvC6nmKibvccrR0gWg/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAGnTbDALPcPEXfsicIlia5X0E9kxOY1OUrVh2ib5SFLvdD1vJmCSRL6sdw/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAKRYRy9RpgIibhC1O82oG6f8PGDBWfAUDEyCLoXN8Kt7fsHUCvYvib4OA/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAz9L7XibQeK13aWZbBcJvt94LFibvlvU4iciawG2XDRqY1x5u1icZ5ojKwzw/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAHHVOzVfiboQmyicVpOQCIsB9xYmKt1lr3Djgg9Qvy1Dic5n3576HBTdew/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAfUcXFviaPT5k4DvZqgRo5HXD1ibpeFGOh8XhaMckaVt2via6xWmJFb7tw/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAz90GYFD1wXQDZBz5sE61tcBa0uDlcGExwbLia8T4pRMOVLAicpibytyhg/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAdYLymDUCYDq3g8pfpRlHJJCtOcT6TBcHj9KS0QW9KWZvicCED5Pw1ug/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAG48N1QXf2Q9y1gA4MjXuk3WhF3SibIPiaD4Aicn49cjxFbWEDH0jL8QWw/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFA2bN1f2X0xDQB1aVxmBNOAzg26UXmtHMCpS6j3LIJnzMSNnHNLiaaCjw/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAtXDMEBkeGDtZYP8SmDBlknVZhaygzmITF60icC8wgUSNZlWp1d9Z9YA/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFADUkXWG7QgurHBqYSXlic3bl2DWdR8wO8ZIUfRJG9rCabfianBYFyIG1A/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAFNjMNz9KqkerepicbHuSAJicGqcMxG8Z1dYgjMPovqp1HtDrUvmia8IUQ/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAmYibr5j6ZYialhGT7vjnjboDCW9kEDTaDEj39ps2p0XKg9z9dUsyShcA/640?wx_fmt=gif",
    "https://mmbiz.qpic.cn/mmbiz_gif/icH7HBpUBYnOOeyqYM0bLWZItoSDJtsFAzKdTHLa50xbNndchgTeEp4sMibhGp7nkibbnZrOVtFTHPHY9RibzuB5HA/640?wx_fmt=gif",
]

HEADERS = {
    "Referer": "https://mp.weixin.qq.com/",
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
}

def main():
    assert len(NAMES) == len(URLS) == 70, f"数量不对: names={len(NAMES)}, urls={len(URLS)}"
    ok = 0
    for i, (name, url) in enumerate(zip(NAMES, URLS), 1):
        fname = f"{i:02d}_{name}.gif"
        fpath = RAW_DIR / fname
        if fpath.exists() and fpath.stat().st_size > 1000:
            print(f"  ⏭ {i:02d}. {name} (已存在)", flush=True)
            ok += 1
            continue
        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
            r.raise_for_status()
            fpath.write_bytes(r.content)
            size_kb = len(r.content) // 1024
            print(f"  ✅ {i:02d}. {name} ({size_kb}KB)", flush=True)
            ok += 1
        except Exception as e:
            print(f"  ❌ {i:02d}. {name}: {e}", flush=True)
        time.sleep(0.3)
    print(f"\n完成: {ok}/70", flush=True)

if __name__ == "__main__":
    main()
