from re import finditer, search

from models import MinimalSource


class Utils:
    @staticmethod
    def extract_code_block(txt: str):
        lst_context = []
        lst_block = []
        lst = finditer(r"```([\s\S]*?)```", txt)
        for element in lst:
            lst_context.append((element.group(1), element.start(1), element.end(1)))
        for content, fc, lc in lst_context:
            s_language = search(r"^\S+", content)
            if not s_language:
                language = "text"
            else:
                language = s_language.group()
            lst_block.append(
                MinimalSource(
                    language=language,
                    first_character_index=fc,
                    last_character_index=lc,
                    content=content,
                )
            )
        return lst_block
