from re import finditer

from .models import MinimalSource


class Utils:
    @staticmethod
    def extract_code(txt: str) -> list[MinimalSource]:
        lst_context = []
        lst_block = []
        lst = finditer(r"```([\s\S]*?)```", txt)
        for element in lst:
            lst_context.append((element.group(1), element.start(1), element.end(1)))
        for content, fc, lc in lst_context:
            header, _, body = content.partition("\n")
            lst_block.append(
                MinimalSource(
                    language=header.strip() or "text",
                    first_character_index=fc,
                    last_character_index=lc,
                    content=body,
                )
            )
        return lst_block

    @staticmethod
    def format_output(
        txt: str, codes: list[tuple[MinimalSource, tuple[str, str]]]
    ) -> str:
        offset = 0
        for code, (stdout, stderr) in codes:
            formatted_output = (
                "\nSandbox execution output:\n"
                f"stdout: {stdout}\n"
                f"stderr: {stderr}\n"
            )
            pos = offset + code.last_character_index + 3
            txt = txt[:pos] + formatted_output + txt[pos:]
            offset += len(formatted_output)
        return txt
