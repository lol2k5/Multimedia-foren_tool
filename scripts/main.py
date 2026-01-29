from misc import extract_mp4_metadata, print_metadata
from json import dumps


if __name__ == "__main__":
    metadata = extract_mp4_metadata(r"video_samples\file_example_MP4_1920_18MG.mp4")
    #print_metadata(metadata)
    print(dumps(metadata, indent=4, default=str, ensure_ascii=False))