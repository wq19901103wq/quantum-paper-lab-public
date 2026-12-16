# 图 5b 仿真设置询问信草稿

收件人按[论文通讯作者栏](https://www.nature.com/articles/s41586-026-10759-2#author-information)和 [arXiv v4](https://arxiv.org/abs/2511.08493v4)填写。2026-12-13 已获授权，已核对默认账号的显示名，已发送列表中未找到同题记录。随后工具提示未获准操作“邮件”，未执行发送。恢复后先核对发件记录，避免重发。若作者提供了数据集内路径，先查文件，再追问缺项。

**To**  Volodymyr Sivak <vladsivak@google.com>, Alexis Morvan <amorvan@google.com>

**Subject**  Reproducing Fig. 5b of Reinforcement learning control of quantum error correction

Dear Dr. Sivak and Dr. Morvan,

I’m independently reproducing the simulations in your paper *Reinforcement learning control of quantum error correction*. Following Supplementary Sections VI B and VII A, I’m trying to match both epoch 0 and the red logical error floor in Fig. 5b using the same noise model.

Would you be able to point me to the relevant configuration or share a pair of example Stim circuits for d = 3, P = 30, at initialization and with all controls set to zero? A path in the published dataset would be very helpful if these are already included.

If examples are unavailable, even a brief clarification of the following would help.

1. How were the irreducible gate error rates and sensitivities sampled, and what was the initial control interval? Was any separate noise applied during idle, measurement or reset?
2. Which memory basis and SI1000 decoder strength did you use? How were the Stim DEM entries counted for the horizontal axis, and how did you convert ten-cycle failures into the plotted logical error rate?

I understand that the implementation is proprietary. The parameter values and evaluation conventions alone would be valuable.

Thank you for your time.

Best regards,
[Your name]
