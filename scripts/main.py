from misc import extract_mp4_metadata, print_metadata


if __name__ == "__main__":
    print_metadata(extract_mp4_metadata(r"video_samples\test_OBS.mp4"))