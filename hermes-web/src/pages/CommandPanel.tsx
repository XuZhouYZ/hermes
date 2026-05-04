import { Input, Button, Radio, Card, Typography, Space, message, InputNumber } from 'antd';
import { useState, useCallback } from 'react';
import { postCommand, postMode, useMode } from '../api/client';

export default function CommandPanel() {
  const [command, setCommand] = useState('');
  const [deadline, setDeadline] = useState(2);
  const [submitting, setSubmitting] = useState(false);
  const { data: modeData, mutate: mutateMode } = useMode();
  const currentMode = modeData?.mode ?? 'auto';

  const handleSubmit = async () => {
    if (!command.trim()) {
      message.warning('请输入命令');
      return;
    }
    setSubmitting(true);
    try {
      await postCommand(command.trim(), deadline);
      message.success('命令已提交');
      setCommand('');
    } catch {
      message.error('命令提交失败');
    } finally {
      setSubmitting(false);
    }
  };

  const handleModeSwitch = useCallback(async (mode: string) => {
    try {
      await postMode(mode);
      message.success(`模式切换为 ${mode}`);
      mutateMode();
    } catch {
      message.error('模式切换失败');
    }
  }, [mutateMode]);

  return (
    <div>
      <Card style={{ background: '#1e1e2e', border: 'none', marginBottom: 24 }}>
        <Typography.Title level={5} style={{ color: '#cdd6f4', marginBottom: 16 }}>命令输入</Typography.Title>
        <Space.Compact style={{ width: '100%', marginBottom: 16 }}>
          <Input
            placeholder="输入自然语言命令，如：制作 Docker 入门视频"
            value={command}
            onChange={(e) => setCommand(e.target.value)}
            onPressEnter={handleSubmit}
            style={{ background: '#11111b', borderColor: '#313244', color: '#cdd6f4' }}
          />
          <Button type="primary" onClick={handleSubmit} loading={submitting}>提交</Button>
        </Space.Compact>
        <Space>
          <Typography.Text type="secondary">截止时间 (小时):</Typography.Text>
          <InputNumber
            min={0.5}
            max={168}
            step={0.5}
            value={deadline}
            onChange={(v) => setDeadline(v ?? 2)}
            style={{ width: 100, background: '#11111b', borderColor: '#313244' }}
          />
        </Space>
      </Card>

      <Card style={{ background: '#1e1e2e', border: 'none' }}>
        <Typography.Title level={5} style={{ color: '#cdd6f4', marginBottom: 16 }}>模式切换</Typography.Title>
        <Space>
          <Typography.Text type="secondary">当前模式:</Typography.Text>
          <Radio.Group value={currentMode} onChange={(e) => handleModeSwitch(e.target.value)} buttonStyle="solid">
            <Radio.Button value="auto">Auto</Radio.Button>
            <Radio.Button value="ceo">CEO</Radio.Button>
          </Radio.Group>
        </Space>
      </Card>
    </div>
  );
}
