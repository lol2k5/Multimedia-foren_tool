from subprocess import run
from os import environ, path
from traceback import print_exc
from collections import defaultdict
from json import loads, dumps
from typing import Any, BinaryIO, Callable, TYPE_CHECKING
from struct import unpack
from datetime import datetime
from os import path


# Khai báo số lượng byte quy định trên 1 chunk
CHUNK_SIZE = 65536

# Danh sách chứa độ lớn nhỏ nhất của từng box
MP4_BOX_MIN_SIZES = {
    # --- Special Boxes ---
    'ftyp': 16, # 8 Header + 4 Major Brand + 4 Minor Version
    'uuid': 24, # 8 Header + 16 Extended Type (UUID)
    
    # --- Container / Standard Boxes (Min: 8 bytes) ---
    # Những box này chứa các box con khác hoặc dữ liệu thô, không có Version/Flags
    'moov': 8, 'trak': 8, 'mdia': 8, 'minf': 8, 'stbl': 8, 
    'mvex': 8, 'moof': 8, 'traf': 8, 'mfra': 8, 'udta': 8,
    'edts': 8, 'dinf': 8, 'ipro': 8, 'sinf': 8, 'chi ': 8, 
    'frma': 8, 'schm': 8, 'iinf': 8, 'skip': 8, 'free': 8, 
    'wide': 8,
    
    # --- Full Boxes (Min: 12 bytes) ---
    # Cấu trúc: Header (8) + Version (1) + Flags (3) = 12 bytes
    
    # 1. Movie & Track Headers
    'mvhd': 12, 'tkhd': 12, 'mdhd': 12, 'mehd': 12, 'trex': 12,
    
    # 2. Media Info Headers
    'vmhd': 12, 'smhd': 12, 'hmhd': 12, 'nmhd': 12,
    
    # 3. Data Reference & Handlers
    'hdlr': 12, 'dref': 12, 'url ': 12, 'urn ': 12,
    
    # 4. Sample Table (Metadata chi tiết về frame)
    'stsd': 12, 'stts': 12, 'ctts': 12, 'stsc': 12, 'stsz': 12, 
    'stz2': 12, 'stco': 12, 'co64': 12, 'stss': 12, 'stsh': 12,
    'padb': 12, 'stdp': 12, 'sdtp': 12, 'sbgp': 12, 'sgpd': 12,
    'cprt': 12, # Copyright
    
    # 5. Fragment Boxes (Quan trọng cho câu hỏi của bạn)
    'mfhd': 12, # Movie Fragment Header
    'tfhd': 12, # Track Fragment Header
    'trun': 12, # Track Run (Sample data trong fragment)
    'tfdt': 12, # Track Fragment Decode Time
    'tfra': 12, # Track Fragment Random Access
    'mfro': 12, # Movie Fragment Random Access Offset
    
    # 6. Metadata / Security
    'meta': 8, 'keys': 12, 'ilst': 8, # Lưu ý: 'ilst' của Apple thường là 8, ISO đôi khi là 12. Để 8 cho an toàn.
    'pssh': 12, # Protection System Specific Header (DRM)
    'elst': 12, # Edit List
}

# Giúp Pylance hiểu được là đang nhắc tới lớp nào trong 1 thư viện
# Phải làm vậy vì không import trực tiếp hashlib._Hash được
if TYPE_CHECKING:
    import hashlib
# Pylance là 1 extension giúp kiểm tra code của bạn,
# dựa vào thư viện typing, đầu ra của hàm, phương thức
# và kí hiệu của người lập trình để hiểu là 1 biến hoặc
# thuộc tính thuộc kiểu dữ liệu, lớp nào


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
        # --verbosity 4 để lọc các metadata ở mức cao nhất
        # --format json để đưa đầu ra thành json
        command = [mp4dump, "--verbosity", "4", "--format", "json", file_path]
        result = run(
            command,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )

        if result.returncode == 0:
            # Nếu thành công thì thực hiện format đầu ra
            metadata = format_mp4dump_output(result.stdout)
            # Và bổ xung header bị thiếu
            parse_missing_time_header(metadata, file_path)
            return metadata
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


def parse_missing_time_header(metadata: defaultdict[str, defaultdict | list | str | int], file_path: str) -> None:
    """
    Mp4dump không thực hiện lấy creation time và modification time nên phải lấy thủ công và bổ xung
    *Lấy được từ mvhd, tkhd, mdhd

    :param metadata: Đầu ra sau xử lý của mp4dump
    :type metadata: defaultdict[str, defaultdict | list | str | int]
    :param file_path: Đường dẫn file
    :type file_path: str
    """

    # Số lượng box trak trong file
    TRAK_COUNT = len(metadata["moov"]["trak"]) if isinstance(metadata["moov"]["trak"], list) else 1
    
    try:
        # Khai báo các biến như vị trí đang xét hiện tại
        offset = 0
        # Biến đếm để kiểm tra là box thứ bao nhiêu
        tkhd_index = 0
        mdhd_index = 0
        
        with open(file_path, "rb") as f:
            # Thực hiện duyệt file
            while True:
                f.seek(offset)
                chunk_data = f.read(CHUNK_SIZE)

                # Cho đến khi không còn gì để đọc
                if not chunk_data:
                    break
                
                # Nếu tìm thấy box mvhd
                mvhd_pos = chunk_data.find(b"mvhd")
                if mvhd_pos != -1:
                    # Thực hiện trích xuất dữ liệu thô
                    raw_data = extract_raw_data_from_a_box(f, offset, mvhd_pos)
                    # Và thực hiện gán header mà mp4dump không trả về
                    assign_time_to_metadata(metadata["moov"]["mvhd"], raw_data)

                # Số lượng box tkhd bằng với trak (thường là 2)
                # Nên sử dụng vòng lặp để đi tìm
                from_which_byte_pos = 0
                while True:
                    # Thực hiện như với box mvhd
                    tkhd_pos = chunk_data.find(b"tkhd", from_which_byte_pos)

                    # Tìm được và số lượng tìm thấy chưa quá số lượng box trak
                    # Phải kiểm tra vì box mdat chứa 1 đống dữ liệu lộn xộn bị 
                    # nén, đôi khi vô tình 4 byte "tkhd" sẽ đứng cạnh nhau và 
                    # dẫn đến tìm thừa ra 1 box giả
                    if tkhd_pos != -1 and tkhd_index < TRAK_COUNT:
                        raw_data = extract_raw_data_from_a_box(f, offset, tkhd_pos)
                        if TRAK_COUNT > 1:
                            assign_time_to_metadata(metadata["moov"]["trak"][tkhd_index]["tkhd"], raw_data)
                        else:
                            assign_time_to_metadata(metadata["moov"]["trak"]["tkhd"], raw_data)

                        # Sau khi thực hiện xong thì tiếp tục tìm
                        from_which_byte_pos += (tkhd_pos + 4)
                        tkhd_index += 1
                    else:
                        break

                # Xử lý tương tụ box tkhd
                from_which_byte_pos = 0
                while True:
                    mdhd_pos = chunk_data.find(b"mdhd", from_which_byte_pos)
                    if mdhd_pos != -1 and mdhd_index < TRAK_COUNT:
                        raw_data = extract_raw_data_from_a_box(f, offset, mdhd_pos)
                        if TRAK_COUNT > 1:
                            assign_time_to_metadata(metadata["moov"]["trak"][mdhd_index]["mdia"]["mdhd"], raw_data)
                        else:
                            assign_time_to_metadata(metadata["moov"]["trak"]["mdia"]["mdhd"], raw_data)
                        from_which_byte_pos += (mdhd_pos + 4)
                        mdhd_index += 1
                    else:
                        break

                # Sau khi quét xong chunk này thì chuyển sang chunk khác
                offset += CHUNK_SIZE - 4
            
    except Exception:
        print_exc()


def assign_time_to_metadata(box: defaultdict[Any], data: bytes) -> None:
    """
    Thực hiện gán trường từ dữ liệu lấy được
    
    :param box: Box tương ứng với phần dữ liệu
    :type box: defaultdict[Any]
    :param data: Phần dữ liệu chay của box đó
    :type data: bytes
    """

    try:
        # Cấu trúc của 1 box
        # version 1: [Size 4][Type 4][Ver 1][Flag 3][Create 4][Mod 4]...
        # version 2: [Size 4][Type 4][Ver 1][Flag 3][Create 8][Mod 8]...
        # pos là vị trí đầu tiên của type
        # Version nằm ở vị trí 8
        # Creation Time nằm ở 12
        version = data[8]
        c_time = 0
        m_time = 0

        # 32-bit
        if version == 0:
            # Lấy 8 byte (4 byte create + 4 byte mod) rồi thực hiện gán
            # Offset bắt đầu từ 12
            times = data[12:20]
            c_time, m_time = unpack('>II', times)
                
        # 64-bit
        elif version == 1:
            # Lấy 16 byte
            times = data[12:28]
            c_time, m_time = unpack('>QQ', times)
                
        # Có hay không có thì cũng gán vào, bằng 0 thì chứng tỏ lỗi
        box["creation_time"] = convert_mp4_time(c_time) if c_time > 0 else None 
        box["modification_time"] = convert_mp4_time(m_time) if c_time > 0 else None

    except:
        print_exc()


def extract_raw_data_from_a_box(file: BinaryIO, offset: int, pos: int) -> bytes | None:
    """
    Trích xuất toàn bộ dữ liệu thô của box đó
    
    :param file: Con trỏ vào file mp4 đang xét
    :type file: BinaryIO
    :param offset: Vị trí byte đầu tiên của chunk
    :type offset: int
    :param pos: Vị trí tên của box trên chunk đang xét
    :type pos: int
    :return: Dữ liệu thô nếu lấy được
    :rtype: bytes | None
    """

    try:
        # Lấy vị trí bắt đầu của box đó
        start_of_the_box = offset + pos -4

        # Di chuyển con trỏ đến đó và đọc 4 byte đầu, tức là độ lớn của box
        file.seek(start_of_the_box)
        size_in_hex = file.read(4)

        # Đổi dữ liệu thô thành số lượng
        size = unpack('>I', size_in_hex)[0]

        # Di chuyển con trỏ đến vị trí đầu và thực hiện trích xuất toàn bộ dữ liệu thô
        file.seek(start_of_the_box)
        return file.read(size)
    
    except Exception:
        print_exc()
        return None


def convert_mp4_time(time: int) -> datetime | int:
    """
    Chuyển đổi thời gian từ số sang xâu
    
    :param time: Description
    :type time: int
    :return: Description
    :rtype: datetime
    """

    try:
        time_gap = 2082844800
        # Convert sang ngày tháng (Quicktime (1904) => Epoch (1970))
        # Chênh lệch 1904 - 1970 là 2082844800 giây
        time = time - time_gap

        # Do datetime là quy chuẩn từ năm 1970
        # Lưu ý nhỏ, datetime nhận được sẽ mặc định được tính theo máy
        # tức là đồng hồ của máy tính thuộc timezone UTC+7, nó sẽ lấy
        # đống byte đọc được, chuyển sang thời gian thực và cộng thêm 
        # 7 giờ
        return datetime.fromtimestamp(time)
    
    except Exception:
        print_exc()
        return 0


def print_metadata(metadata: defaultdict[Any]) -> None:
    """
    In metadata ra dạng dễ đọc hơi (1 chút), nói chung là quay về dạng json

    :param metadata: metadata lọc được qua hàm extract_mp4_metadata
    :type metadata: defaultdict[Any]
    """
    try:
        print(dumps(metadata, indent=4, default=str, ensure_ascii=False))
    except Exception:
        print_exc()


def print_metadata_box(metadata: defaultdict[Any], depth: int = 0) -> None:
    """
    Liệt kê các box tìm thấy được
    
    :param metadata: metadata lọc được qua hàm extract_mp4_metadata
    :type metadata: defaultdict[Any]
    :param depth: thụt lề bao nhiêu
    :type depth: int
    """

    try:    
        # Tạo thụt đầu dòng
        prefix = " " * 4 * depth  

        for key, value in metadata.items():
            # Kiểm tra kiểu dữ liệu
            # Nếu là list thì in theo dạng [tên_box] #số_thứ_tự
            if isinstance(value, list):
                for i, item in enumerate(value):
                    # Nếu nó là 1 box thì thực hiện in thông tin
                    if isinstance(item, (defaultdict, list)):
                        print(f"{prefix}[{key}] #{i + 1}")
                        print_metadata_box(item, depth + 1)

            # Nếu là defaultdict thì thực hiện in và gọi đệ quy như bình thường
            elif isinstance(value, defaultdict):
                print(f"{prefix}[{key}]")
                print_metadata_box(value, depth + 1)
    except Exception:
        print_exc()


def hash_check(file_path: str, type: Callable[[], "hashlib._Hash"]) -> str | None:
    """
    Hàm thực hiện băm chung
    
    :param file_path: Đường dẫn đến file
    :type file_path: str
    :param type: Khai báo của lớp thuật toán
    :type type: Callable[[], hashlib._Hash]
    :return: Dãy được băm theo thuật toán chỉ định
    :rtype: str | None
    """

    hashser = type()
    
    try:
        with open(file_path, 'rb') as f:
            while True:
                # Đọc file theo chunk
                data = f.read(CHUNK_SIZE)
                
                if not data:
                    break
                
                # Cập nhập mỗi chunk vào kết quả
                hashser.update(data)
                
        # Trả về kết quả dạng chuỗi hexa
        return (hashser.hexdigest())
        
    except FileNotFoundError:
        print("Lỗi không đọc được file")
        return None
    except Exception:
        print_exc()
        return None


def find_box_pos(file_path: str, box_to_search: str) -> tuple[int, int]:
    """
    Hàm tìm vị trí 1 box trong file mp4
    
    :param file_path: Đường dẫn đến file mp4
    :type file_path: str
    :param box_to_search: Tên box
    :type box_to_search: str
    :return: Vị trí cùng với offset tìm thấy, vị trí thực sẽ = offset + pos - 4,
    không tìm thấy thì trả về offset = CHUNK_SIZE * n và pos = -1,
    lỗi trả về CHUNK_SIZE = 0 và pos = -1
    :rtype: tuple[int, int]
    """

    try:
        offset = 0
        pos = -1

        with open(file_path, "rb") as f:
            while True:
                # Đọc chunk đó
                f.seek(offset)
                chunk_data = f.read(CHUNK_SIZE)

                # Không đọc được thì thoát ra
                if not chunk_data:
                    break

                # Tìm thử, nếu thấy thì thoát ra
                pos = chunk_data.find(box_to_search.encode())
                if pos != -1:
                    break

                # Nếu không thì tìm tiếp
                offset += CHUNK_SIZE - 4

        return offset, pos
    
    except FileNotFoundError:
        print("Lỗi! không tìm thấy file")
        return 0, -1

    except Exception:
        print_exc()
        return 0, -1
    

def get_min_size(box_type: str) -> int:
    """
    Trả về kích thước tối thiểu của box.
    Nếu box lạ không có trong dict, mặc định là 8 (Standard Header).
    
    :param box_type: Tên loại box
    :type box_type: str
    :return: Size bé nhất của box đó
    :rtype: int
    """

    # Mặc định nếu không có trong từ điển thì để là 8
    # Sau 1 thời gian, quyết định để là 0 vì box lạ này
    # về lý thuyết không tồn tại trong cấu trúc file mp4?
    return MP4_BOX_MIN_SIZES.get(box_type, 0)


def file_copy(source_path: str, destination_path: str) -> None:
    """
    Hàm copy file theo từng byte 1, đang thử nghiệm,
    có thể sẽ được thay bằng hàm có sẵn

    :param source_path: Đường dẫn chứa file cần copy
    :type source_path: str
    :param destination_path: Đường dẫn copy đến, nếu là thư mục thì 
    file được copy trùng tên file gốc
    :type destination_path: str
    :raises FileNotFoundError: Nếu không tìm được file gốc hay thư 
    mục đích thì trả về lỗi này
    """

    try:
        # Kiểm tra điều kiện gây lỗi
        if path.exists(destination_path) and path.isfile(source_path):
            # Nếu như là đường dẫn đến thư mục, thực hiện 
            # nối tên file với đường dẫn
            if path.isdir(destination_path):
                file_name = path.basename(source_path)
                destination_path = path.join(destination_path, file_name)
            
            # Thực hiện copy từng byte 1
            with open(source_path, "rb") as s:
                with open(destination_path, "wb") as d:
                    while True:
                        chunk_data = s.read(CHUNK_SIZE)
                        if chunk_data:
                            d.write(chunk_data)
                        else:
                            break

        else:
            raise FileNotFoundError("Lỗi, không tìm thấy đường dẫn file gốc hay đường dẫn đích")

    except FileNotFoundError as e :
        print(e.with_traceback())
    except Exception:
        print_exc()


def extract_metadata_using_exiftool(file_path: str) -> dict[str, Any] | None:
    """
    Lấy metadata sử dụng exiftool, mp4dump thật ra lại không đọc được 1 số metadata có
    giá trị cao trong giám định

    :param file_path: Đường dẫn đến file
    :type file_path: str
    :return: metadata được trả về
    :rtype: dict[str, Any]
    """

    exiftool = environ.get("EXIFTOOL_PATH", r"exiftool\exiftool.exe")
    if not path.exists(exiftool):
        print("Không tìm thấy đường dẫn của exiftool")
        return None
    
    try:
        # Thực hiện chạy câu lệnh để phân tích file qua đường dẫn được đưa:
        # exiftool.exe -j -a -api QuickTimeUTC=1 "đường_dẫn_đến_file_mp4"
        # Còn lại thì gần như là i chang cách xử lý mp4
        command = [exiftool, "-j", "-a", "-api", "QuickTimeUTC=1", file_path]
        result = run(
            command,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )

        if result.returncode == 0:
            metadata = loads(result.stdout, object_pairs_hook=dupplicate_handling)[0]
            return metadata
        else:
            print("Lỗi trong khi chạy tool")
            return None
        
    except Exception:
        print_exc()
        return None
    

def print_only_true_rules(checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> None:
    """
    Hàm chỉ in các luật đã vi phạm

    :param checklist: Checklist hiện tại
    :type checklist: dict[str, list[bool, str]  |  dict[str, list[bool, str]]]
    """

    try:
        # Thực hiện duyệt
        for rule_name in checklist:
             # Đệ quy cho đến khi tìm được luật rồi mới in ra
            if isinstance(checklist[rule_name], dict):
                print_only_true_rules(checklist[rule_name])
            elif checklist[rule_name][0]:
                print(checklist[rule_name][1])

    except Exception:
        print_exc()


def extract_time_by_exiftool(file_path: str) -> dict[str, Any] | None:
    """
    Lấy metadata liên quan đến thời gian sử dụng exiftool vì công cụ
    có động đến các metadata trong hộp XMP nên sẽ cần thiết trong công
    cuộc kiểm tra

    :param file_path: Đường dẫn đến file
    :type file_path: str
    :return: metadata được trả về
    :rtype: dict[str, Any]
    """

    exiftool = environ.get("EXIFTOOL_PATH", r"exiftool\exiftool.exe")
    if not path.exists(exiftool):
        print("Không tìm thấy đường dẫn của exiftool")
        return None
    
    try:
        # Trường hợp đặc biệt, có vể công cụ exiftool đã thực hiện ghi đè lên
        # file 1 hộp XMP nên trường thời gian lấy được là từ hộp này, trong khi
        # phần thời gian chính gốc lại không bị chỉnh sửa, nên giờ phải từ lấy nó
        # ra để kiểm tra.
        command = [exiftool, "-a", "-G1", "-s", "-time:all", "-json", file_path]
        result = run(
            command,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )

        if result.returncode == 0:
            metadata = loads(result.stdout)[0]
            return metadata
        else:
            print("Lỗi trong khi chạy tool")
            return None
        
    except Exception:
        print_exc()
        return None


def print_v(string: str) -> None:
    """
    Hàm chỉ thực hiện in nếu có verbose

    :param string: Sâu cần in
    :type string: str
    """

    if environ["VERBOSE"]:
        print(string)


def extract_metadata_using_ffprobe(file_path: str) -> dict[str, defaultdict[str, Any]] | None:
    """
    Lấy metadata qua ffprobe, chủ yếu là lấy các Video frame và bitrate


    :param file_path: Đường dẫn đến file
    :type file_path: str
    :return: metadata được trả về
    :rtype: dict[str, dict[str, Any]]
    """

    ffprobe = environ.get("FFPROBE_PATH", r"ffmpeg_essentials_build\bin\ffprobe.exe")
    if not path.exists(ffprobe):
        print("Không tìm thấy đường dẫn của ffprobe")
        return None
    
    try:
        # Lấy bitrate
        command_1 = [ffprobe, 
                     "-v", "error", 
                     "-show_entries", "stream=codec_type,bit_rate", 
                     "-of", "json", 
                     file_path]
        
        # Lấy Video Frame
        command_2 = [ffprobe, 
                     "-v", "error", 
                     "-select_streams", "v", 
                     "-show_entries", "frame=pict_type,pkt_pts_time,best_effort_timestamp_time", 
                     "-of", "json", 
                     file_path]
        
        bitrate_result = run(
            command_1,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )

        vframe_result = run(
            command_2,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )

        if bitrate_result.returncode == 0 and vframe_result.returncode == 0:
            metadata = {
                "streams": loads(bitrate_result.stdout)["streams"],
                "frames": loads(vframe_result.stdout)["frames"]
            }
            format_ffprobe_output(metadata)

            return metadata
        
        else:
            print("Lỗi trong khi chạy tool")
            return None
        
    except Exception:
        print_exc()
        return None
    

def format_ffprobe_output(output: dict[str, dict[str, Any]]) -> None:
    """
    Format đầu ra thành dạng dễ truy xuất hơn
    
    :param output: Metadata ở dạng json
    :type output: dict[str, dict[str, Any]]
    """

    try:
        new_streams = defaultdict(list)
        new_frames = defaultdict(list)

        # Với bitrate, xét trường hợp có thể có nhiều trak
        # nên để cho đơn gian, ta lưu thành dạng 1 list cho
        # mỗi loại
        for stream in output["streams"]:
            new_streams[stream["codec_type"]].append(float(stream["bit_rate"]))

        output["streams"] = new_streams

        # Với frame, chỉ lọc lấy I và B, B thì chỉ kiểm tra
        # xem là có tồn tại hay không
        for frame in output["frames"]:
            if frame["pict_type"] == "I":
                new_frames["I"].append(float(frame["best_effort_timestamp_time"]))
            elif frame["pict_type"] == "B":
                new_frames["has_B"] == "True"
        
        if "has_B" not in new_frames:
            new_frames["has_B"] = False

        output["frames"] = new_frames
            
    except Exception:
        print_exc()
        return None