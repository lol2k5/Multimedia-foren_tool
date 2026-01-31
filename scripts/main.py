from misc import extract_mp4_metadata, print_metadata, print_metadata_box
from json import dumps


if __name__ == "__main__":
    metadata = extract_mp4_metadata(r"video_samples/file_example_MP4_1920_18MG.mp4")
    print("Sơ đồ các box:")
    print_metadata_box(metadata)
    print("Metadata:")
    print_metadata(metadata)