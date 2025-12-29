#!/bin/bash

# 视频合成脚本
# 自动生成于 2025-12-29T01:50:37.452240

# 步骤1: 创建视频片段列表
cat > video_list.txt << EOF
file 'output/full_test/videos/1-01_mock.mp4'
file 'output/full_test/videos/1-02_mock.mp4'
file 'output/full_test/videos/1-03_mock.mp4'
file 'output/full_test/videos/2-01_mock.mp4'
file 'output/full_test/videos/2-02_mock.mp4'
file 'output/full_test/videos/2-03_mock.mp4'
file 'output/full_test/videos/3-01_mock.mp4'
file 'output/full_test/videos/3-02_mock.mp4'
file 'output/full_test/videos/3-03_mock.mp4'
file 'output/full_test/videos/4-01_mock.mp4'
file 'output/full_test/videos/4-02_mock.mp4'
file 'output/full_test/videos/4-03_mock.mp4'
file 'output/full_test/videos/4-04_mock.mp4'
file 'output/full_test/videos/5-01_mock.mp4'
file 'output/full_test/videos/5-02_mock.mp4'
file 'output/full_test/videos/5-03_mock.mp4'
file 'output/full_test/videos/6-01_mock.mp4'
file 'output/full_test/videos/6-02_mock.mp4'
file 'output/full_test/videos/6-03_mock.mp4'
file 'output/full_test/videos/6-04_mock.mp4'
file 'output/full_test/videos/7-01_mock.mp4'
file 'output/full_test/videos/7-02_mock.mp4'
file 'output/full_test/videos/7-03_mock.mp4'
file 'output/full_test/videos/7-04_mock.mp4'
file 'output/full_test/videos/8-01_mock.mp4'
file 'output/full_test/videos/8-02_mock.mp4'
file 'output/full_test/videos/8-03_mock.mp4'
file 'output/full_test/videos/8-04_mock.mp4'
EOF

# 步骤2: 合并视频片段
ffmpeg -f concat -safe 0 -i video_list.txt -c copy temp_video.mp4

# 步骤3: 合并音频
# ffmpeg -i audio1.mp3 -i audio2.mp3 ... -filter_complex concat=n=N:v=0:a=1 temp_audio.mp3

# 步骤4: 合成最终视频
ffmpeg -i temp_video.mp4 -i temp_audio.mp3 -vf subtitles=output/full_test/subtitles/wf_20251229_015025_subtitle.srt -c:v libx264 -c:a aac wf_20251229_015025_final.mp4

# 清理临时文件
rm -f video_list.txt temp_video.mp4 temp_audio.mp3

echo "视频合成完成: wf_20251229_015025_final.mp4"