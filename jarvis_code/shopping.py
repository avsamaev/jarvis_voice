"""Use only the configured local shopping list and exact active item matches."""
import re

ENTITY = "todo.shopping_list"

def match_key(text):
    return " ".join(text.lower().replace("ё","е").split())

async def shopping(s, services):
    add = re.fullmatch(r"(?:добавь|запиши) (?:в список покупок (.+)|(.+) в список покупок)",s)
    check = re.fullmatch(r"(?:есть ли|есть) (.+) в списке покупок",s)
    done = re.fullmatch(r"отметь (.+?) (?:как )?купленн(?:ым|ой|ыми|ое|ую|ые)",s)
    show = s in ("что купить","список покупок","что в списке покупок","прочитай список покупок")
    if not (add or check or done or show):return None
    data={"entity_id":ENTITY}
    result=await services.async_call("todo","get_items",{**data,"status":["needs_action"]},
                                     blocking=True,return_response=True)
    items=result[ENTITY]["items"]
    if show:
        return ", ".join(x["summary"] for x in items[:20]) or "Список покупок пуст."
    name=(add[1] or add[2]) if add else (check or done)[1]
    matches=[x for x in items if match_key(x["summary"])==match_key(name)]
    if check:
        return "Есть в списке." if matches else "В списке нет."
    if add:
        if matches:return "Уже есть в списке."
        await services.async_call("todo","add_item",{**data,"item":name},blocking=True)
        return "Добавлено в список покупок."
    if not matches:return "В списке нет такой покупки."
    if len(matches)>1 or not matches[0].get("uid"):return "Не удалось выбрать одну покупку."
    await services.async_call("todo","update_item",{**data,"item":matches[0]["uid"],"status":"completed"},blocking=True)
    return "Готово, покупка отмечена."
