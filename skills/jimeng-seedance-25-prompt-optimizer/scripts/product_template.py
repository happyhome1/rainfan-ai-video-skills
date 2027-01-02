"""Shared checks for the model-facing Rainfan template. No platform calls or text edits."""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

HEADER = re.compile(r"^【([^】\n]+)】\s*$")
ALIAS = re.compile(r"产品([A-Z]+)(?![a-zA-Z0-9])")
BIND = re.compile(r"^产品([A-Z]+)[ \t　:：，,、\-—]*(?:\n[ \t]*)?{{Mixed ([1-9]\d*)}}", re.M)
MIXED = re.compile(r"{{Mixed ([1-9]\d*)}}")
OLD_NAME = re.compile(r"(?:样品|商品|款式|产品|款)[甲乙丙丁戊己庚辛壬癸]|(?:样品|商品|款式)[A-Z]\b|产品(?:[a-z]|[0-9０-９])")
SKU = re.compile(r"(?:\bSKU\b|SKU[-#:：]?\w+|(?:款号|货号|色号|型号|雨范|[产商]品[A-Z]?|文胸|内衣|款式)[「」:：#-]*[A-Za-z-]*\d{3,}|\d{3,}[A-Za-z]?(?:款|型|文胸|内衣|号色))", re.I)
SCOPE = re.compile(r"产品|商品|样品|文胸|内衣|胸罩|罩杯|杯[面身缘型口垫]|肩带|底围|下围|侧翼|前中|背扣|蕾丝|花绣|刺绣|绣线|滚边|五金|吊坠|这款|这件|那款|那件|主图|款色|色号|同款同色|串色|[深浅亮暗]色款")
ABSOLUTE = re.compile(r"黑檀色|雾蓝色|檀木色|鼠尾草色|奶油色|焦糖色|玛瑙色|燕麦奶|奶油杏|杏仁色|象牙白|奶油白|香槟金|蜜桃粉|雾霾蓝|牛油果绿|克莱因蓝|蒂芙尼蓝|银白|米白|黑白|枣红|酒红|粉白|裸粉|珍珠白|珊瑚粉|燕麦色|咖啡色|香槟色|奶茶色|肤色|豆沙色|杏色|藕色|卡其|驼色|雾霾色|玫瑰金|孔雀蓝|抹茶绿|莫兰迪|薰衣草紫|[浅深纯亮暗淡正暖冷鲜粉奶雾裸米炭天宝藏乌焦烟橄榄墨嫩柔绯桔砖珊瑚][黑白红橙黄绿青蓝紫粉棕灰褐金银杏驼咖]|[黑白红橙黄绿青蓝紫粉棕灰褐金银杏咖肤裸铜驼][色款调系]|(?:[深浅亮暗冷暖]色|撞色|拼色|双色|多色|两色|同色|配色|颜色|色名|色号|(?:一|二|两|三|多)种颜色|款色|换色|串色|变色|底色|色差)|#[0-9a-f]{3,8}(?![0-9a-f])|(?:rgb|hsl)a?\(|pantone|(?<![A-Za-z])(?:ivory|white|black|pink|beige|golden?|gold|silver|blue|green|purple|violet|peach|brown|grey|gray|yellow|red|indigo|maroon|coral|champagne|nude|navy|orange|cream|khaki|blush)(?![A-Za-z])",re.I)
SHORT = re.compile(r"[黑白红橙黄绿青蓝紫粉棕灰褐金银杏咖](?:的)?(?=(?:产品|商品|样品|内衣|文胸|肩带|杯面|杯身|侧翼|滚边|刺绣|蕾丝|花纹|绣线|前中|下围|那件|这件|那款|这款|那只|这只|和|与|款|[，。、；“”「」]|$))")
SPECIFIC = re.compile(r"扇贝形|扇贝状|[一二三四五六七八九两\d]+[枚朵颗道粒](?:\w{0,4})?(?:绣花|花朵|小花|花绣|短横带|饰扣|金属扣|吊坠|蝴蝶结)|叶片纹|限定款|专属花型")


def letter(n):
    result = ""
    while True:
        n, digit = divmod(n, 26)
        result = chr(65 + digit) + result
        if not n:
            return result
        n -= 1


def plain(line):
    normalized = unicodedata.normalize("NFKC", line)
    return re.sub(r"[\s\u200b-\u200f\ufeff]+", "", normalized)


PRODUCT_TONE = re.compile(r"(?:产品[A-Z]*|文胸|内衣|商品|样品|衣身|杯面|肩带|底围|下围|刺绣|蕾丝|滚边|侧翼)[」”】)]*(?:的|本身|为|是|呈|采用|使用|保留|带有|必须|换成|变为|改成|仍然|主色|整体|主打|保持|不变成|[：:]){0,3}$")
ACTION = re.compile(r"这款|那款|第[一二三四五]件|挑[选出]|(拿|换|改|变|选|取|提|切)(成|到|出|起|下|了)?(?:一件|另一件|那个|这个)?$")


# Attribute each mention separately. A costume and a product can share a clause.
ITEM = re.compile(r"产品[A-Z]*|商品|内衣|文胸|样品|罩杯|杯[面身缘型口垫底侧边]|肩带|底围|下围|侧翼|前中|背扣|滚边|这件|这款|那件|那款|主图")
NON_PRODUCT = re.compile(
    r"背景墙|背景板|背景|台面|衣柜|柜门|地毯|墙纸|包装盒|礼盒|礼袋|灯串|灯泡|灯笼|灯饰|灯带|圆球|妆容|腮红|发色|口红|"
    r"下装|上装|半裙|衣服|道具|外穿|发饰|高光|裙摆|毛衣|袖口|袖子|顶灯|光晕|布帘|布料背景|发圈|手链|纸面|家具|陈列柜|"
    r"橱窗|门板|镜框|衣杆|柜体|侧墙|柜子|红酒|粉末|手指甲|色温|手机|手腕|长甲|人像|展台|桌面|桌布|展示架|展柜|软垫|纸袋|"
    r"拉手|路人|戒圈|纸页|雪面|雪台|松枝|口袋|雪花|木柜|墙面|墙壁|窗帘|幕布|地砖|地板|布景|门框|衣架|挂架|人台|手套|"
    r"手镯|硬镯|戒指|美甲|甲面|指甲|头发|长发|短发|发髻|发丝|发夹|眸子|眼睛|瞳孔|唇妆|肤质|皮肤|上衣|衬衫|短袖|外套|"
    r"衣裙|裤子|长裤|裙子|连衣裙|绒帽|帽子|球饰|灯光|灯点|柔光|日光|侧光|光斑|轮廓光|底光|光线|白光|金光|彩色摄影|"
    r"黑白摄影|灰阶|深度白膜|圣诞帽|帽檐|帽边|绒球|上臂|发带|发卡|发箍|发绳|项链|耳环|领口|耳坠|发尾|护腕|镜面|窗纱|相框|"
    r"抱枕|灯罩|帘布|台灯|手帕|肌肤|手背|手机壳|墙板|卡纸|手部|桌旗|花瓶|地面|沙发|围巾|垫布|裙装|衬衣|甲尖|靠枕|手袋|"
    r"画册|封面|指尖美甲|头饰|陈设|装饰球|运动鞋|台布|鞋子|花束|裤腿|边桌|垫子|外衫|西装|毛巾|人物脸部|反光|妆面|灯影|"
    r"光源|光带|光束|点光|光点|背景光|手提袋|沙发垫|木桌|卡片|相册|客厅|餐厅|礼帽|睡衣|西服|丝巾|长裙|裤装|细链|靠垫|"
    r"鞋面|甲片|布袋|书封|挂画|木板|纹墙面|桌板|丝带|窗格|布幔|小桌|厚帘|靠背|墙砖|沙发布|床单|美瞳|外搭|背景布|背景纸|"
    r"甲油|挂杆|餐桌|格衬衫|桌|帽沿|单肩包|衣领|绒衫|针织衫|睡袍|头巾|围裙|上身衣物|T恤|披肩|卫衣|领带|领结|外衣|T恤衫|"
    r"托盘|墙布|床品|手环|腕带|杯垫|头带|围脖|耳饰|耳钉|墙画|壁纸|礼服|便签|皮带|墙|裤|指套|袖|床罩|小卡|束发带|窗花|"
    r"帘子|装饰画|墙饰|室内光|玻璃|服装|摄影背景|壁画|小卡片|梳妆台"
)
DECOR = re.compile(
    SPECIFIC.pattern + "|" +
    r"罗纹|螺纹|坑条|绞花|压花|提花纹|针织纹|竖筋|绗缝|平纹|浮纹|花纹|花型|花色|印花|绣花|刺绣|图案|纹样|纹路|绣饰|刺花|织纹|压纹|斜纹|编织纹|波浪边|缎光|蕾丝边|钉花|绣边|图腾|"
    r"织花|拉丝纹|蝴蝶饰|小吊饰|水玉点|菱形纹|丝滑纹|绣线|绣面|叶片纹|花边|珍珠扣|纹理|细纹|暗纹|提花|碎花|小花朵|浮雕|"
    r"镂空|蕾丝|花绣|绣纹|绣有|绣着|压花|烫花|水钻|钉珠|亮片|吊坠|蝴蝶结|缎带|缎面|丝绒|网纱|珠花|装饰扣|金属扣|金属环|"
    r"饰片|波点|千鸟格|格子|方格|菱格|豹纹|条纹|格纹|几何纹|竖纹|横纹|水波纹|网眼|花瓣纹|蕾边|贴花|绣片|花饰|绣字|花朵"
    r"|(?i:(?<![a-z])lace(?![a-z])|embroid[a-z]*|floral|polka[- ]?dots)"
)
# A material claim is product-specific when it names the item/part, not a nearby garment.
MATERIAL = re.compile(
    r"棉质|纯棉|全棉|精梳棉|棉布|乳胶|真丝|丝绸|绸缎|雪纺|天鹅绒|尼龙|聚酯纤维|锦纶|氨纶|莫代尔|冰丝|羊毛|亚麻|绒面|皮革"
)
CLAUSE = re.compile(r"[，。；！？,;!?\n]")
TONE = re.compile(ABSOLUTE.pattern + "|" + SHORT.pattern +
    r"|藕粉|琉璃金|安哥拉红|性感黑|芋泥紫|裸杏|奶杏|雾霭蓝|薄荷绿|雾粉|奶咖|豆沙粉|香芋紫|雾紫|玫粉|银灰|裸肤|浅咖|姜黄|酒红|炭灰|樱花粉|薰衣草紫|珊瑚橘|冰川蓝|"
    r"(?:(?<=以)|(?<=为)|(?<=是)|(?<=呈)|(?<=换成)|(?<=改成))[\u4e00-\u9fff]{0,5}?[黑白红橙黄绿青蓝紫粉棕灰金银杏咖](?=为主|色|[。，“”」]|$)", re.I)


MODIFIERS = r"(?:的|色|款|小|大|短|长|细|浅|深|亮|圆|尖|绒|珍珠|串|三角|毛|木质|木|图片|摄影|质感|镂空|菱格|蕾丝|绣|细竖纹|宽|薄|指尖|绒毛|丝绸|棉质|棉|皮质|金属|针织|宽松|格纹|碎花|条纹|罗纹|纯棉|丝绸|棉布|花纹|图案|花边|波点|蕾丝|绣花|蝴蝶结|长袖|短袖|领口|小号|连衣|蓬松|毛边){0,8}"
OBJECT_AFTER = re.compile(MODIFIERS + "(?:" + NON_PRODUCT.pattern + ")")


def independent(left, right):
    """An explicit neighbouring head noun beats an unrelated word on the same line."""
    if re.search(r"(?:产品[A-Z]+|商品|主图|内衣|文胸|这款|这件)[」”】)]*(?:本身)?(?:是|为|换成|采用|改成|变为|变成|呈|做成|选用|换为)$", left):
        return False
    # Look through short modifiers, without walking across verbs to the next object.
    tail = re.match(MODIFIERS, right).end()
    if ITEM.match(right, tail) or ITEM.match(right):
        return False
    if re.match(r"光(?!滑)|打光|灯光|波光|色温", right):
        return True
    if OBJECT_AFTER.match(right):
        return True
    # Compare the last explicit owner. A preceding prop cannot hide a later product.
    nearest = max(NON_PRODUCT.finditer(left), key=lambda x: x.end(), default=None)
    if not nearest or ITEM.search(left[nearest.end():]):
        return False
    return bool(re.fullmatch(r"(?:的|上|边|处|内|面|外|中|则|下|仍|是|为|以|呈|采用|带有|带|有|缀|戴|印|显示|换成|保持|保留|改成|变成|染成|换为|改为|加上|避免|印着|绣着|可见|露出|挂着|打着|沿|装饰|别着|小|清晰|自然|细微|表面|浅浅的|一枚|一朵|一个|绣上|可保留|贴着|点缀|装有|带着|系有|位置|沿用|依旧|别了|映出|投下|照出|:|：){0,8}", left[nearest.end():]))


def surface_risk(line, *, direct=False, shot=False, negative=False):
    """Product appearance, including elliptical descriptions such as '避开主要花纹'."""
    text = plain(line)
    text = re.sub(r"无彩色纹理(?=[^，。,]{0,14}深度白膜)|皮肤纹理|肌肤纹理|皮肤细纹|木纹|掌纹|指纹|水波纹光影", "·", text)
    for part in CLAUSE.split(text):
        if direct or ITEM.search(part) or re.search(r"杯|带身|内衬|面料", part):
            for m in MATERIAL.finditer(part):
                if not independent(part[:m.start()], part[m.end():]):
                    return True
        for match in DECOR.finditer(part):
            left, right = part[:match.start()], part[match.end():]
            if independent(left, right):
                continue
            if direct or negative or shot or ITEM.search(part) or SPECIFIC.search(part):
                return True
            if re.search(r"边缘|杯|布面|带身|花纹|细纹|内衬|面料|主图|商品|这件|那件",part):
                return True
    return False


def color_risk(line, *, direct=False, negative=False, shot=False):
    text = plain(line)
    if re.search(r"先(?:深后浅|浅后深)|(?:偏深|偏浅|偏亮|偏暗|较深|较浅|深浅)(?:的)?(?:一件|这件|那件|款|放|在)|(?:产品[A-Z]|这件|那件).{0,3}(?:偏深|偏浅|深一档|浅一档)", text):
        return True
    # These common words contain a colour character, but do not describe a hue.
    text = re.sub(r"旁白|对白|明白|表白|留白|留黑|空白|黑场|白场|黑屏|白屏|黑边裁切|白平衡|眼白|黑板|黑白摄影|黑白照片|白膜", "·", text)
    for part in CLAUSE.split(text):
        for match in TONE.finditer(part):
            left, right = part[:match.start()], part[match.end():]
            if independent(left, right):
                continue
            if not SCOPE.search(part) and re.search(r"自然肤色|人物肤色|她的肤色|肌肤|面颊|眼影|肤色自然", part):
                continue
            if direct or PRODUCT_TONE.search(left) or SCOPE.search(part) or ACTION.search(left):
                return True
            if shot or negative:
                return True
        if direct and not TONE.search(part) and (re.search(r'(?<![角神特])色', part) or
                re.search(r"(?:[黑白粉红棕金银蓝灰青紫绿黄杏咖]|色)(?:刺绣|镶边|绣|带|边|版|款|纹|身|底|调|系列|、|$)", part)):
            return True
    return False


def template_errors(text, products=None):
    """Check native Mixed text, optionally against a predeclared letter -> main input map."""
    text = text.replace("\r\n", "\n").strip()
    if not products and "【产品】" not in text:
        return ["没有产品登记却引用产品代号"] if ALIAS.search(text) else []
    errors, rows = [], []
    section = ""
    for num,line in enumerate(text.splitlines(),1):
        header = HEADER.fullmatch(line.strip())
        if header:
            section = header[1]
        elif line.strip():
            rows.append((num,section,line.strip()))
    block = "\n".join(line for _,sec,line in rows if sec=="产品")
    matches = BIND.findall(block)
    mapping = {key:int(num) for key,num in matches}
    if not matches or len(mapping)!=len(matches) or len(set(mapping.values()))!=len(mapping):
        errors.append("【产品】每个代号须单独起行，唯一对应主图，例如 产品A　{{Mixed 1}}")
    if set(mapping)!={letter(i) for i in range(len(mapping))}:
        errors.append("产品代号须从产品A开始连续分配，补图不新增代号")
    if products is not None and mapping!=products:
        errors.append("产品代号和主图编号与计划不符")
    for n,sec,line in rows:
        pos=f"【{sec or '正文'}】第{n}行"
        value=plain(line)
        direct=sec=="产品"
        if SKU.search(MIXED.sub("",value)):
            errors.append(pos+" 含款号或单款外观清单，移到图像核对记录")
        context = dict(direct=direct, negative=sec=="负面提示词", shot=sec in {"总体描述","镜头"})
        if color_risk(line, **context):
            errors.append(pos+" 疑似产品颜色文字，外观只由图锁定，逐句核实归属")
        if surface_risk(line, **context):
            errors.append(pos+" 疑似商品纹样、材质或装饰，核实归属，保留握点和变化")
        if OLD_NAME.search(value) or re.search(r"(?:样品|商品|款式)[A-Z](?![A-Za-z])",value):
            errors.append(pos+" 统一按产品A、产品B等引用")
        if set(ALIAS.findall(value))-mapping.keys():
            errors.append(pos+" 使用未登记的产品代号")
        if not direct and set(MIXED.findall(line)).intersection(MIXED.findall(block)):
            errors.append(pos+" 商品主图和补图只在产品段绑定，正文用产品代号")
    return errors


def main():
    parser=argparse.ArgumentParser(description="检查单条模型正文的产品代号、主图和商品外观残留")
    parser.add_argument("prompt",type=Path)
    args=parser.parse_args()
    try:
        content=args.prompt.read_text(encoding="utf-8-sig")
        if not content.strip():
            raise ValueError("正文为空")
        errors=template_errors(content)
        if "【镜头】" in content:
            section=content.split("【镜头】",1)[1].split("【负面提示词】",1)[0]
            missing={k for k,_ in BIND.findall(content)} - set(ALIAS.findall(section))
            if missing:
                errors.append("镜头缺少实际出镜代号 " + "、".join("产品"+k for k in sorted(missing)))
        if "【产品】" not in content:
            errors.append("未找到产品段，本命令只检查商品模板")
    except (OSError,ValueError) as e:
        parser.exit(2,str(e)+"\n")
    print(json.dumps({"errors":errors,"semantic_review_required":True},ensure_ascii=False,indent=2))
    return 2 if errors else 0


if __name__=="__main__":
    sys.exit(main())
