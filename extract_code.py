from re import finditer, search

from model import MinimalSource


class Utils:
    @staticmethod
    def extract_code_block(txt: str):
        lst_context = []
        lst_block = []
        lst = finditer(r"```([\s\S]*?)```", txt)
        for element in lst:
            lst_context.append((
                element.group(1),
                element.start(1), 
                element.end(1)
            ))
        for context, fc, lc in lst_context:
            s_language = search(r'^\S+', context)
            if not s_language:
                print(f"Error: nothing in block_code (index:{fc})")
                return 
            language = s_language.group()
            lst_block.append(MinimalSource(
                language=language,
                first_character_index=fc,
                last_character_index=lc,
                context=context
            ))
        return lst_block