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
# Remove only explicit non-merchandise noun phrases when checking a line with mixed roles.
OTHER = re.compile(r"(?:[暖冷深浅淡明亮柔乳金米裸棕银灰粉红黑白蓝绿黄橙紫茶木杏肤香槟琥珀绒色漆硬珍珠金属哑光透明纯素条纹针织短长袖领花形]{1,12}的?)?(?:背景墙|背景板|背景|台面|衣柜|柜门|地毯|墙纸|包装盒|礼盒|礼袋|灯串|灯泡|灯笼|灯饰|灯带|圆球|妆容|腮红|发色|口红|下装|上装|半裙|衣服|道具|外穿|发饰|亮片|高光|裙摆|毛衣|袖口|袖子|顶灯|光晕|布帘|布料背景|发圈|手链|纸面|家具|陈列柜|橱窗|门板|镜框|衣杆|柜体|侧墙|柜子|饰品|红酒|粉末|手指甲|色温|手机|手腕|长甲|人像|展台|桌面|桌布|展示架|展柜|软垫|纸袋|拉手|路人|戒圈|纸页|雪面|雪台|松枝|口袋|雪花|木柜|墙面|墙壁|窗帘|幕布|地砖|地板|布景|门框|衣架|挂架|人台|手套|手镯|硬镯|戒指|美甲|甲面|指甲|头发|长发|短发|发髻|发丝|发夹|眸子|眼睛|瞳孔|唇妆|口红|肤质|皮肤|上衣|衬衫|短袖|外套|衣裙|裤子|长裤|裙子|连衣裙|绒帽|帽子|球饰|灯光|灯点|柔光|日光|侧光|光斑|轮廓光|底光|光线|白光|金光|彩色摄影|黑白摄影|灰阶|深度白膜|留白|留黑|旁白|对白|明白|表白)")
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


def color_risk(line, *, direct=False, negative=False, shot=False):
    """Catch explicit product colors without banning independent set or wardrobe colors."""
    text = plain(line)
    if re.search(r"先(?:深后浅|浅后深)|(?:偏深|偏浅|偏亮|偏暗|较深|较浅|深浅)(?:的)?(?:一件|这件|那件|款|放|在)|(?:产品[A-Z]|这件|那件).{0,3}(?:偏深|偏浅|深一档|浅一档)", text):
        return True
    if direct:
        return bool(re.search(r'(?<![角神特])色', text) or ABSOLUTE.search(text) or SHORT.search(text) or
                    re.search(r"(?:[黑白粉红棕金银蓝灰青紫绿黄杏咖]|色)(?:刺绣|镶边|绣|带|边|版|款|纹|身|底|调|系列|、|$)", text))
    # Never treat a backdrop or an ordinary costume as a color for the item beside it.
    for clause in re.split(r"[，。；！？,;!?\n]", text):
        if not clause:
            continue
        mention = ABSOLUTE.search(clause) or SHORT.search(clause)
        if mention and PRODUCT_TONE.search(clause[:mention.start()]):
            return True
        if not SCOPE.search(clause) and re.search(r"自然肤色|人物肤色|她的肤色|肌肤|面颊|眼影|肤色自然", clause):
            continue
        residual = OTHER.sub("", clause)
        is_item = SCOPE.search(residual) or shot and re.search(r"配色|换色|颜色|色块|同色|变色|异色", residual)
        named = ABSOLUTE.search(residual) or SHORT.search(residual)
        if not named:
            continue
        prefix = residual[:named.start()]
        if is_item or ACTION.search(prefix) or (negative and not OTHER.search(clause)):
            return True
        if shot and (not OTHER.search(clause) or re.search(
                r"先|后|依次|切换|展示|这件|那件|这个|那个|拿|举|提|选|买|挑|入画|出画|放的", prefix)):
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
        if SKU.search(MIXED.sub("",value)) or (SPECIFIC.search(value) and (direct or SCOPE.search(value))):
            errors.append(pos+" 含款号或单款外观清单，移到图像核对记录")
        if color_risk(line,direct=direct,negative=sec=="负面提示词",shot=sec in {"总体描述","镜头"}):
            errors.append(pos+" 疑似产品颜色文字，外观只由图锁定，逐句核实归属")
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
