# 气口与时间映射

先人工理解语义并结合局部ASR/波形确认keep ranges。不把silencedetect输出直接当EDL，不照搬本条切点。EDL格式：`{"fps":30,"clips":[{"source_in_frame":82,"source_out_frame":170}]}`，入点包含、出点排除，帧率与源视频一致，正向有序且不重叠。此数字只用于说明格式。

`python3 scripts/apply_edit_plan.py SOURCE EDL_JSON EDITED.mp4 --captions SOURCE_CAPTIONS_JSON --ffmpeg FFMPEG`。脚本生成剪后素材、mapping.json和captions.json；它只执行已确认计划，不识别重说或验证切口听感。字幕输入必须是源时间字幕，不能把已映射字幕再映射一次。预览可用`--preview-height 1280`，会保留画幅。

段内事件换算：output_time = output_in + source_time - source_in。被删除区间的主题提示可延后至下一保留段起点，属于淘汰take的信息必须删除/改成正确take字头；不能机械夹到最近帧后仍提前显示后文。durationInFrames用保留段帧数总和，进度条终点同步修改。建立字幕和卡片事件的输出时间后，才生成Remotion工程与剪映字幕。

剪后再ASR检查漏句、重复、顺序；对新切口与首尾试听。原片与剪后片音轨不再应逐包一致，验证成片音轨与剪后音轨，检查累计漂移、点击音和尾音。没有音频感知时明确听感未验证。
