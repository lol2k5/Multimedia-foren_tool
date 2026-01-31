from subprocess import run
from os import environ, path
from traceback import print_exc
from collections import defaultdict
from json import loads, dumps
from typing import Any


def extract_mp4_metadata(file_path: str) -> defaultdict[str, defaultdict | list | str | int] | None:
    """
    Lọc metadata từ file mp4 ra theo box
    
    :param file_path: Đường dẫn đến file cần lọc
    :type file_path: str
    :return: Metadata được phân loại dưới dạng từ điển
    :rtype: defaultdict[str, defaultdict | list | str | int] | None
    """

    # Tìm đường đẫn đến file mp4dump.exe
    mp4dump = environ.get("MP4DUMP_PATH", r"mp4dump_tools\bin\mp4dump.exe")
    if not path.exists(mp4dump):
        print("Không tìm thấy đường dẫn của mp4dump")
        return None
    
    try:
        # Thực hiện chạy câu lệnh để phân tích file qua đường dẫn được đưa:
        # mp4dump.exe --verbosity 1 --format json "đường_dẫn_đến_file_mp4"
        # --verbosity 1 để lọc các metadata ở mức thông tin
        # --format json để đưa đầu ra thành json
        command = [mp4dump, "--verbosity", "1", "--format", "json", file_path]
        result = run(
            command,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )

        if result.returncode == 0:
            # Nếu thành công thì thực hiện format đầu ra
            return format_mp4dump_output(result.stdout)
        else:
            print("Lỗi trong khi chạy tool")
            return None

    except Exception:
        print_exc()
        return None
    

def format_mp4dump_output(output: str) -> defaultdict[str, defaultdict | list | str | int] | None:
    """
    Format đầu ra thành dạng từ điển
    
    :param output: Metadata ở dạng json
    :type output: str
    :return: Metadata được phân loại thành từ điển
    :rtype: defaultdict[str, defaultdict | list | str | int] | None
    """

    try:
        # Khai báo biến chứa kết quả trả về, chuyển xâu về dạng list gồm các box
        metadata = defaultdict(defaultdict)
        dict_output: list[dict[str, list | str | int]] = loads(output, object_pairs_hook=dupplicate_handling)
        # Hàm loads của json khi phân tích 1 dict mà có các key trùng nhau thì có xu hướng
        # chỉ lấy giá trị cuối cùng được ghi, xử dụng hook để tránh việc mất dữ liệu lúc format

        for box in dict_output:
            # Ở mỗi box, ta lọc lấy tên ra
            name = box.get("name")        
            box.pop("name")

            # Khởi tạo 1 biến tạm để trỏ vào box cần cập nhật
            curent_box = None

            # Kiểm tra xem đã có tên box ở trong chưa
            # Nếu chưa thì trỏ trực tiếp vào tên box
            if name not in metadata:
                curent_box = metadata[name]
            
            # Nếu có rồi thì xử lý khác
            else:
                # Đưa phần từ điển chứa thông tin thành list các box 
                # cùng tên trên cùng 1 cấp
                if not isinstance(metadata[name], list):
                    metadata[name] = [metadata[name]]
                
                # Khởi tạo box mới để chứa thông tin và thêm nó vào list
                another_box = defaultdict(defaultdict)
                metadata[name].append(another_box)

                # Trỏ biến tạm này vào box cần thêm thông tin
                curent_box = another_box

            # Bắt đầu đưa thông tin vào box được trỏ vào
            for key, value in box.items():
                if key != "children":
                    curent_box[key] = value

            # Nếu có box con thì cho xử lý riêng
            if "children" in box:
                for sub_box in box.get("children"):
                    sub_name = sub_box.get("name")
                    children_handling(sub_box, sub_name, curent_box)

        return metadata
    
    except:
        print_exc()
        return None
    

def dupplicate_handling(list_of_tuple: list[tuple[str, Any]]) -> dict[str, list]:
    """
    Giải quyết vấn đề trùng nhiều key với nhau.

    *Khi hàm loads xử lý 1 dict bằng cách trước tiên chuyển dict đó
    thành list gồm các tuple 2 phần tử, là khóa và giá trị, sau đó
    mới duyệt qua list này và thực hiện gán khóa với giá trị, dẫn đến
    nếu gặp các khóa trùng nhau thì chỉ có giá trị cuối cùng được lưu.
    
    => Nếu trùng khóa thì đưa hết các giá trị vào thành 1 list, tránh
    mất metadata.
    
    :param list_of_tuple: Dạng tiền xử lý trước khi hàm loads thực hiện gán lại 
    :type list_of_tuple: list[tuple[str, Any]]
    :return: Dict với đầy đủ thông tin
    :rtype: dict[str, list]
    """

    # Dict đầu ra
    box: dict[list] = dict()

    # Với mỗi cặp khóa và giá trị, thực hiện gán vào các list chứa giá trị
    # tương ứng với các khóa
    for key_value in list_of_tuple:
        if key_value[0] not in box:
            box[key_value[0]] = [key_value[1]]
        else:
            box.get(key_value[0]).append(key_value[1])

    # Với các list chỉ có 1 phần tử, gán lại giá trị cho khóa đó
    for key in box:
        if len(box.get(key)) == 1:
            box[key] = box.get(key)[0]

    return box


def children_handling(children: dict[str, str | dict], name: str, parent: defaultdict[str, defaultdict | list | str | int]) -> None:
    """
    Xử lý trường hợp có box con trong 1 box khác
    
    :param children: Box con
    :type children: dict[str, str | dict]
    :param name: Tên để gán cho box con
    :type name: str
    :param parent: Box cha 
    :type parent: defaultdict[str, defaultdict | list | str | int]
    """

    try:
        # Khai báo biến chứa đầu ra và loại tên ra khỏi dict 
        children.pop("name")
        current_box = None

        if name not in parent:
            parent[name] = defaultdict(defaultdict)
            current_box = parent[name]
        else:
            if not isinstance(parent[name], list):
                parent[name] = [parent[name]]
            another_box = defaultdict(defaultdict)
            parent[name].append(another_box)
            current_box = another_box

        for key, value in children.items():
            if key != "children":
                current_box[key] = value

        if "children" in children:
            for sub_children in children.get("children"):
                sub_name = sub_children.get("name")
                children_handling(sub_children, sub_name, current_box)

    
    except:
        print_exc()


def print_metadata(metadata: defaultdict[Any], depth: int = 0) -> None:
    """
    In metadata ra dạng dễ đọc hơi (1 chút), nói chung là quay về dạng json
    
    :param metadata: metadata lọc được qua hàm extract_mp4_metadata
    :type metadata: defaultdict[Any]
    :param depth: thụt lề bao nhiêu
    :type depth: int
    """

    # for key in metadata:
    #     if isinstance(metadata[key], defaultdict):
    #         print(f"{" " * 2 * depth}[{key}]:")
    #         print_metadata(metadata[key], depth + 1)
    #     else:
    #         print(f"{" " * 2 * depth}{key}: {metadata[key]}")

    print(dumps(metadata, indent=4, default=str, ensure_ascii=False))


def print_metadata_box(metadata: defaultdict[Any], depth: int = 0) -> None:
    """
    Liệt kê các box tìm thấy được
    
    :param metadata: metadata lọc được qua hàm extract_mp4_metadata
    :type metadata: defaultdict[Any]
    :param depth: thụt lề bao nhiêu
    :type depth: int
    """

    # Tạo thụt đầu dòng
    prefix = " " * 4 * depth  

    for key, value in metadata.items():
        # Kiểm tra kiểu dữ liệu
        # Nếu là list thì in theo dạng [tên_box] #số_thứ_tự
        if isinstance(value, list):
            for i, item in enumerate(value):
                print(f"{prefix}[{key}] #{i + 1}")
                
                # Nếu còn box khác thì thực hiện gọi đệ quy
                # Dùng if để tránh gọi đệ quy quá nhiều lần
                if isinstance(item, defaultdict):
                    print_metadata_box(item, depth + 1)

        # Nếu là defaultdict thì thực hiện in và gọi đệ quy như bình thường
        elif isinstance(value, defaultdict):
            print(f"{prefix}[{key}]")
            print_metadata_box(value, depth + 1)