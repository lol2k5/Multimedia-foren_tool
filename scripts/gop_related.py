from misc import extract_metadata_using_ffprobe


def check_exiftool_time(file_path: str, checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    

    :param file_path: _description_
    :type file_path: str
    :param checklist: _description_
    :type checklist: dict[str, list[bool, str]  |  dict[str, list[bool, str]]]
    :return: _description_
    :rtype: int
    """