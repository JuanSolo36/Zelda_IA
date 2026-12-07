import React, { useMemo } from 'react';
import { DesktopOverlayApp } from './desktop/DesktopOverlayApp';
import { ControlCenterApp } from './control-center/ControlCenterApp';

export const App: React.FC = () => {
  const isOverlayMode = useMemo(() => {
    const params = new URLSearchParams(window.location.search);
    return params.get('mode') === 'overlay';
  }, []);

  if (isOverlayMode) {
    return <DesktopOverlayApp />;
  }

  return <ControlCenterApp />;
};

export default App;
