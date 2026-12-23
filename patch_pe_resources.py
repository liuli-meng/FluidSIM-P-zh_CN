import struct, json, os

_HERE = os.path.dirname(os.path.abspath(__file__))
BACKUP_BIN = os.path.join(_HERE, "backup", "bin")
OUT_BIN = os.path.normpath(os.path.join(_HERE, "..", "Pneumatic软件", "Pneumatic", "bin"))
SCRATCH = _HERE

PE_TRANS = {
    # App / Doc / File
    '\nFS\nFS\n\n\nFluidSIM.ct\nFS Document': '\nFS\nFS\n\n\nFluidSIM.ct\nFluidSIM 文档',
    'Ausgabe.prn': 'output.prn',
    'Drucker-Dateien (*.prn)|*.prn|Alle Dateien (*.*)|*.*||': '打印机文件 (*.prn)|*.prn|所有文件 (*.*)|*.*||',
    'Alle Dateien (*.*)': '所有文件 (*.*)',
    'Unbenannt': '未命名',
    'eine unbenannte Datei': '未命名文件',
    'Öffnen': '打开',
    'Speichern unter': '另存为',
    'Speichern unter...': '另存为...',
    'Speichern': '保存',
    'Neu': '新建',
    'In Datei drucken': '打印到文件',
    'auf %1': '到 %1',
    'in %1': '到 %1',
    'auf': '到',
    'Drucke': '正在打印',
    'Seite %u': '第 %u 页',
    'Seite %u\nSeiten %u-%u\n': '第 %u 页\n第 %u-%u 页\n',
    '&Eine Seite': '单页(&O)',
    '&Zwei Seiten': '双页(&T)',
    '&Drucken...': '打印(&P)...',
    '&Nächste': '下一页(&N)',
    '&Vorherige': '上一页(&R)',
    'Ver&größern': '放大(&I)',
    'Ver&kleinern': '缩小(&O)',
    '&Schließen': '关闭(&C)',
    '&Verbergen': '隐藏(&H)',

    # Menu 128 fallback
    '&Datei': '文件(&F)',
    '&Neu\tStrg+N': '新建(&N)\tCtrl+N',
    'Ö&ffnen...\tStrg+O': '打开(&O)...\tCtrl+O',
    'Drucker&einrichtung...': '打印设置(&R)...',
    'Letzte Datei': '最近的文件',
    '&Beenden': '退出(&X)',
    '&Ansicht': '视图(&V)',
    '&Symbolleiste': '工具栏(&T)',
    'S&tatusleiste': '状态栏(&S)',

    # Status indicators
    'ER': '扩展',
    'UF': '大写',
    'NUM': '数字',
    'RF': '滚动',
    'ÜB': '改写',
    'MA': '录制',

    # MFC StringTable prompts / errors
    'Erstellt ein neues Dokument.\nNeu': '创建新文档。\n新建',
    'Öffnet ein bestehendes Dokument.\nÖffnen': '打开现有文档。\n打开',
    'Schließt das aktive Dokument.\nSchließen': '关闭当前文档。\n关闭',
    'Speichert das aktive Dokument.\nSpeichern': '保存当前文档。\n保存',
    'Speichert das aktive Dokument unter neuem Namen.\nSpeichern unter': '以新名称保存当前文档。\n另存为',
    'Ändert die Druckoptionen.\nSeite einrichten': '更改打印选项。\n页面设置',
    'Ändert den Drucker und die Druckoptionen.\nDruckereinrichtung': '更改打印机和打印选项。\n打印设置',
    'Druckt das aktive Dokument.\nDrucken': '打印当前文档。\n打印',
    'Zeigt ganze Seiten an.\nSeitenansicht': '显示整页预览。\n打印预览',
    'Öffnet dieses Dokument.': '打开此文档。',
    'Löscht die Markierung.\nLöschen': '删除所选内容。\n删除',
    'Löscht alles.\nAlles löschen': '清除全部内容。\n全部清除',
    'Kopiert die Markierung und überträgt sie in die Zwischenablage.\nKopieren': '复制所选内容并放入剪贴板。\n复制',
    'Entfernt die Markierung und überträgt sie in die Zwischenablage.\nAusschneiden': '剪切所选内容并放入剪贴板。\n剪切',
    'Sucht den angegebenen Text.\nSuchen': '查找指定文本。\n查找',
    'Fügt den Inhalt der Zwischenablage ein.\nEinfügen': '插入剪贴板内容。\n粘贴',
    'Wiederholt die letzte Aktion.\nWiederholen': '重复上一操作。\n重复',
    'Ersetzt einen bestimmten Text durch einen anderen.\nErsetzen': '用其他文本替换指定文本。\n替换',
    'Markiert das gesamte Dokument.\nAlles markieren': '选中整个文档。\n全选',
    'Macht die letzte Aktion rückgängig.\nRückgängig': '撤销上一操作。\n撤销',
    'Wiederholt die vorher rückgängig gemachte Aktion.\nWiederherstellen': '恢复之前撤销的操作。\n恢复',
    'Öffnet ein weiteres Fenster für das aktive Dokument.\nNeues Fenster': '为当前文档打开另一个窗口。\n新建窗口',
    'Ordnet die Symbole im unteren Bereich des Fensters an.\nSymbole anordnen': '在窗口底部排列图标。\n排列图标',
    'Ordnet die Fenster überlappend an.\nÜberlappende Fenster': '以层叠方式排列窗口。\n层叠窗口',
    'Ordnet die Fenster nebeneinander an.\nFenster nebeneinander': '以平铺方式排列窗口。\n平铺窗口',
    'Teilt das aktive Fenster in Ausschnitte.\nTeilen': '将当前窗口拆分为多个窗格。\n拆分',
    'Zeigt Programm-Informationen, Versionsnummer und Copyright an.\nInfo': '显示程序信息、版本号和版权信息。\n关于',
    'Verläßt die Anwendung; fragt, ob Dokumente gespeichert werden sollen.\nBeenden': '退出应用程序；提示保存文档。\n退出',
    'Wechselt zum nächsten Fensterausschnitt.\nNächster Ausschnitt': '切换到下一个窗格。\n下一窗格',
    'Springt zum vorherigen Fensterausschnitt zurück.\nVorheriger Ausschnitt': '切换回上一个窗格。\n上一窗格',
    'Blendet die Symbolleiste ein oder aus.\nSymbolleiste ein-/ausschalten': '显示或隐藏工具栏。\n切换工具栏',
    'Blendet die Statusleiste ein oder aus.\nStatusleiste ein-/ausschalten': '显示或隐藏状态栏。\n切换状态栏',
    'Ändert die Fenstergröße.': '更改窗口大小。',
    'Ändert die Position des Fensters.': '更改窗口位置。',
    'Verkleinert das Fenster zu einem Symbol.': '将窗口最小化为图标。',
    'Vergrößert das Fenster zu voller Größe.': '将窗口最大化为全屏。',
    'Wechselt zum nächsten Dokumentfenster.': '切换到下一个文档窗口。',
    'Wechselt zum vorherigen Dokumentfenster.': '切换到上一个文档窗口。',
    'Schließt das aktive Fenster und fordert zur Dokumentspeicherung auf.': '关闭当前窗口并提示保存文档。',
    'Stellt das Fenster in seiner normalen Größe wieder her.': '将窗口还原为正常大小。',
    'Aktiviert die Task-Liste.': '激活任务列表。',
    'Aktiviert dieses Fenster.': '激活此窗口。',
    'Beendet die Seitenansicht.\nSeitenansicht beenden': '退出打印预览。\n退出打印预览',
    'Keine Fehlermeldung verfügbar.': '没有可用的错误信息。',
    'Es wurde versucht, eine nicht unterstützte Operation auszuführen.': '试图执行不受支持的操作。',
    'Eine benötigte Ressource ist nicht verfügbar.': '所需资源不可用。',
    'Nicht genügend Speicher.': '内存不足。',
    'Ein unerwarteter Fehler ist aufgetreten.': '发生意外错误。',
    'Ungültiger Dateiname.': '无效的文件名。',
    'Fehler beim Öffnen des Dokuments.': '打开文档时出错。',
    'Fehler beim Speichern des Dokuments.': '保存文档时出错。',
    'Änderungen in %1 speichern?': '是否保存对 %1 的更改？',
    'Fehler beim Erzeugen eines leeren Dokuments.': '创建空文档时出错。',
    'Die Datei ist zu groß zum Öffnen.': '文件太大，无法打开。',
    'Der Druckauftrag konnte nicht gestartet werden.': '无法启动打印作业。',
    'Die Hilfe konnte nicht aufgerufen werden.': '无法打开帮助。',
    'Interner Anwendungsfehler.': '应用程序内部错误。',
    'Befehl fehlgeschlagen.': '命令失败。',
    'Nicht genügend Speicher vorhanden, um Operation auszuführen.': '内存不足，无法执行操作。',
    'Einträge in der Systemregistrierung wurden entfernt, und die INI-Datai (falls vorhanden) wurde gelöscht.': '系统注册表项已移除，INI 文件（如存在）已删除。',
    'Es wurde nicht jeder Eintrag in der Systemregistrierung (oder die ganze INI-Datei) entfernt.': '未能移除所有系统注册表项（或整个 INI 文件）。',
    'Dieses Programm benötigt die Datei %s, die auf diesem System nicht gefunden wurde.': '此程序需要文件 %s，但在系统上找不到该文件。',
    'Programm verbunden mit Export-%s (fehlt) in Datei %s. Auf diesem Computer ist evtl. eine nichtkompatible Version von %s installiert.': '程序链接到文件 %s 中缺失的导出函数 %s。此计算机上可能安装了不兼容版本的 %s。',
    'Geben Sie bitte eine ganze Zahl ein.': '请输入一个整数。',
    'Geben Sie bitte eine Zahl ein.': '请输入一个数字。',
    'Geben Sie bitte eine ganze Zahl zwischen %1 und %2 ein.': '请输入介于 %1 和 %2 之间的整数。',
    'Geben Sie bitte eine Zahl zwischen %1 und %2 ein.': '请输入介于 %1 和 %2 之间的数字。',
    'Geben Sie bitte nicht mehr als %1 Zeichen ein.': '请勿输入超过 %1 个字符。',
    'Wählen Sie bitte eine Schaltfläche.': '请选择一个按钮。',
    'Geben Sie bitte eine ganze Zahl zwischen 0 und 255 ein.': '请输入介于 0 和 255 之间的整数。',
    'Geben Sie bitte eine positive ganze Zahl ein.': '请输入一个正整数。',
    'Geben Sie bitte ein Datum und/oder eine Zeit ein.': '请输入日期和/或时间。',
    'Geben Sie bitte eine Währung ein.': '请输入货币数值。',
    'Unerwartetes Dateiformat.': '意外的文件格式。',
    '%1\nDiese Datei konnte nicht gefunden werden.\nÜberprüfen Sie, ob der korrekte Pfad und Dateiname angegeben wurde.': '%1\n找不到此文件。\n请检查路径和文件名是否正确。',
    'Das Ziellaufwerk ist voll.': '目标驱动器已满。',
    'Lesen von %1 ist nicht möglich, da von anderem Anwender geöffnet.': '无法读取 %1，因为它正被其他用户打开。',
    'Schreiben auf %1 ist nicht möglich, da schreibgeschützt oder von anderem Anwender geöffnet.': '无法写入 %1，因为它为只读或正被其他用户打开。',
    'Beim Lesen von %1 ist ein unerwarteter Fehler aufgetreten.': '读取 %1 时发生意外错误。',
    'Beim Schreiben von %1 ist ein unerwarteter Fehler aufgetreten.': '写入 %1 时发生意外错误。',
    'Lesen ist wegen der Eigenschaft Nur-Schreiben nicht möglich.': '由于只写属性，无法读取。',
    'Schreiben ist wegen der Eigenschaft Nur-Lesen nicht möglich.': '由于只读属性，无法写入。',
    'Systemunterstützung für elektronische Post kann nicht geladen werden.': '无法加载电子邮件系统支持。',
    'Die System-DLL für elektronische Post ist ungültig.': '电子邮件系统 DLL 无效。',
    '"Nachricht senden" scheiterte beim Senden der Nachricht.': '“发送消息”未能发送该消息。',
    'Kein Fehler aufgetreten.': '没有发生错误。',
    'Ein unbekannter Fehler ist beim Zugriff auf %1 aufgetreten.': '访问 %1 时发生未知错误。',
    '%1 wurde nicht gefunden.': '找不到 %1。',
    '%1 enthält eine ungültige Pfadangabe.': '%1 包含无效的路径。',
    '%1 konnte nicht geöffnet werden, da zu viele Dateien geöffnet sind.': '无法打开 %1，因为打开的文件过多。',
    'Zugriff auf %1 wurde verwehrt.': '拒绝访问 %1。',
    'Eine ungültige Dateikennung war mit %1 verbunden.': '与 %1 关联的文件句柄无效。',
    'Das Verzeichnis %1 konnte nicht entfernt werden, da es das aktuelle Verzeichnis ist. ': '无法删除目录 %1，因为它是当前目录。',
    '%1 konnte nicht erstellt werden, da das Verzeichnis voll ist.': '无法创建 %1，因为目录已满。',
    'Positionierungsfehler auf %1.': '%1 上发生定位错误。',
    'Ein Hardware-E/A-Fehler wurde während des Zugriffs auf %1 gemeldet.': '访问 %1 时报告硬件 I/O 错误。',
    'Eine Zugriffsverletzung ist während des Zugriffs auf %1 aufgetreten.': '访问 %1 时发生共享/访问冲突。',
    'Eine Sperrverletzung ist während des Zugriffs auf %1 aufgetreten.': '访问 %1 时发生锁定冲突。',
    'Beim Zugriff auf %1 wurde ein voller Datenträger gemeldet.': '访问 %1 时磁盘已满。',
    'Es wurde versucht, auf eine Stelle hinter dem Ende von %1 zuzugreifen.': '试图访问超出 %1 末尾的位置。',
    '%1 ist nur lesbar. Es wurde versucht, darauf zu schreiben.': '%1 为只读文件，试图对其写入。',
    '%1 ist lesegeschützt. Es wurde versucht, davon zu lesen.': '%1 为只写/读保护文件，试图从中读取。',
    '%1 besitzt ein falsches Format.': '%1 格式错误。',
    '%1 enthielt ein unerwartetes Objekt.': '%1 包含意外对象。',
    '%1 enthält ein falsches Schema.': '%1 包含错误的架构。',
    'Pixel': '像素',

    # Common Buttons & Labels
    'OK': '确定',
    '&OK': '确定(&O)',
    'Abbrechen': '取消',
    '&Abbrechen': '取消(&C)',
    'Cancel': '取消',
    '&Cancel': '取消(&C)',
    'Hilfe': '帮助',
    '&Hilfe': '帮助(&H)',
    'Help': '帮助',
    '&Neu': '新建(&N)',
    'Standard': '标准',
    '&Finish': '完成(&F)',
    '&Next >>': '下一步(&N) >>',
    'Activate': '激活',
    'Minimize': '最小化',
    'Close Window': '关闭窗口',
    'Preview': '预览',
    'Vorschau': '预览',
    '&Vorschau': '预览(&P)',
    'Delete': '删除',
    'Löschen': '删除',
    'Alle löschen': '全部清除',
    'Insert': '插入',
    'Ü&bernehmen': '应用(&A)',
    'Zurücksetzen': '重置',
    'Durchsuchen...': '浏览...',
    'Auswählen...': '选择...',
    'Refresh List': '刷新列表',
    'Dialog': '对话框',
    'Dialogfeld': '对话框',

    # fdezopc.dll dialogs
    'Select OPC Server': '选择 OPC 服务器',
    'Server Node ("\\\\server" or "server" or "www.server.com")': '服务器节点 ("\\\\server" 或 "server" 或 "www.server.com")',
    'Server Name': '服务器名称',
    'Available servers': '可用服务器',
    'Add Item': '添加数据项',
    'Use native type': '使用原生类型',
    'Bool': '布尔型 (Bool)',
    'Short': '短整型 (Short)',
    'Long': '长整型 (Long)',
    'Double': '双精度型 (Double)',
    'String': '字符串 (String)',
    'Access Path': '访问路径',
    'Item Name': '数据项名称',
    'Browse items:': '浏览数据项:',
    'Data Type': '数据类型',

    # ad_dsd.dll dialogs
    'Signalglied': '信号元件',
    'Text einblenden': '显示文本',
    'Signaltyp': '信号类型',
    'Farbe': '颜色',
    'Signallinie': '信号线',
    'Beschreibung einblenden': '显示描述',
    'Pfeil am Anfang': '起点箭头',
    'Pfeil am Ende': '终点箭头',
    'Text': '文本',
    'Rahmen': '边框',
    'Breite': '宽度',
    'Breite:': '宽度:',
    'Höhe': '高度',
    'Höhe:': '高度:',
    'Schriftgrad': '字号',
    'Vertikale Ausrichtung': '垂直对齐',
    'Horizontale Ausrichtung': '水平对齐',
    'Diagramm': '图表',
    '1. Text einblenden': '显示第 1 文本',
    '2. Text einblenden': '显示第 2 文本',
    'Schleife': '循环',
    'Startspalte': '起始列',
    'Startnummer': '起始编号',
    'Anzahl': '数量',
    'Zustände': '状态',
    'Nummerierung': '编号',
    'Grundzustand': '初始状态',
    'Linienfarbe': '线条颜色',
    'Schrittweite': '步长',
    'Darstellung': '显示方式',
    'Pfeile einblenden': '显示箭头',
    'Gitter einblenden': '显示网格',
    'Funktionsdiagramm': '功能图',
    'Textspalten': '文本列',
    'Zeilenhöhe': '行高',
    'Diagrammspalten': '图表列',
    'Signalverknüpfung': '信号逻辑连接',
    'ODER-Bedingung / Signalverzweigung': '“或”条件 / 信号分支',
    'UND-Bedingung': '“与”条件',
    'Stützstelle': '节点',
    'Auftrennen': '断开',
    'Zeile einfügen': '插入行',
    'Zeile löschen': '删除行',
    'Zoom 1:1': '缩放 1:1',
    'Zoom +': '放大 +',
    'Zoom -': '缩小 -',
    'Undo': '撤销',
    'Redo': '重做',
    'Eigenschaften...': '属性...',

    # fl_sim_p.exe Dialogs
    'Presentation': '演示文稿',
    'Edit Presentation...': '编辑演示文稿...',
    'New Presentation...': '新建演示文稿...',
    'Window List': '窗口列表',
    'Print': '打印',
    'Printer': '打印机',
    '&Name:': '名称(&N):',
    '&Properties...': '属性(&P)...',
    'Status:': '状态:',
    'Type:': '类型:',
    'Where:': '位置:',
    'Comment:': '注释:',
    'Print to fi&le': '打印到文件(&L)',
    'Print range': '打印范围',
    '&All': '全部(&A)',
    'Pages': '页码',
    '&from:': '从(&F):',
    '&to:': '到(&T):',
    '&Selection': '所选内容(&S)',
    'Copies': '份数',
    'Number of &copies:': '打印份数(&C):',
    'C&ollate': '逐份打印(&O)',
    'Scale factor': '缩放比例',
    'Fit to paper size': '适应纸张大小',
    'Margin adjustment': '页边距调整',
    'Left': '左',
    'Top': '上',
    'Alignment': '对齐方式',
    'Rotate': '旋转',
    'Flip': '翻转',
    'FluidSIM Registration': 'FluidSIM 注册',
    'Online Registration (Requires internet access)': '在线注册（需要互联网连接）',
    'Call Festo to receive your individual registration key': '致电 Festo 获取您的个人注册密钥',
    'FluidSIM will now be registered': '现在将注册 FluidSIM',
    'Please contact Festo under the phone number\n +86 xxxxxx\nto receive your individual registration key.': '请联系 Festo（电话：+86 xxxxxx）获取您的个人注册密钥。',
    'Please enter the individual registration key that\nyou have just copied from the FluidSIM registration site.': '请输入您刚从 FluidSIM 注册网站复制的个人注册密钥。',
    'Registration key': '注册密钥',
    'License ID': '许可证 ID',
    'FluidSIM is being registered.\nPlease wait...': '正在注册 FluidSIM，请稍候...',
    'FluidSIM could not contact the registration server directly.\nThus, FluidSIM will now run your internet browser.\nPlease get your individual registration key from the registration site\nand copy it into the edit field you will find in the next dialog.': 'FluidSIM 无法直接连接注册服务器。\n因此，FluidSIM 将启动您的网络浏览器。\n请从注册网站获取个人注册密钥，并复制到下一个对话框的输入框中。',

    'Setpoint Card': '设定值卡',
    'Sollwerte': '设定值',
    'Rampen': '斜坡时间',
    'Betriebsart': '工作模式',
    'Umschaltzeit abwarten': '等待切换时间',
    'Sollwerte weiterschalten': '步进切换设定值',
    'Externe Auswahl': '外部选择',
    'Antriebsaggregat': '动力单元',
    'Druckbegrenzungsventil': '溢流阀',
    'Betriebsdruck': '工作压力',
    'Pumpe': '泵',
    'Fördermenge': '流量',
    'Interne Leckage': '内部泄漏',
    'InterneLeckage': '内部泄漏',
    'Kraftprofil': '力曲线',
    'Konstante Kraft': '恒定力',
    'Variable Kraft': '可变力',
    'Wertebereich': '数值范围',
    'Kolbenstellung': '活塞位置',
    'Kraft': '力',
    'Öffnungsgrad': '开度',
    'Ö&ffnungsgrad einblenden': '显示开度(&O)',
    'TIFF-Export': 'TIFF 导出',
    'TIFF Export': 'TIFF 导出',
    'Beschreibung': '描述',
    'Auflösung': '分辨率',
    '100 dpi (Optimiert für Bildschirmdarstellung)': '100 dpi（针对屏幕显示优化）',
    '200 dpi (Optimiert für FAX-Versand)': '200 dpi（针对传真发送优化）',
    '300 dpi (Optimiert für Druckerausgabe)': '300 dpi（针对打印输出优化）',
    'Benutzerdefiniert': '自定义',
    'Monochrome (Fax Group 4)': '单色 (Fax Group 4)',
    'Verzögerung': '延时',
    'Anzugverzögerung': '吸合延时',
    'Variable': '变量',
    'Abfallverzögerung': '释放延时',
    'Zeitbegrenzung': '时间限制',
    'Pneumatischer Anschluss': '气动接口',
    'Anschlussbezeichnung': '接口名称',
    'Werte einblenden': '显示数值',
    'Druck [bar/MPa]': '压力 [bar/MPa]',
    'Durchfluss [l/min]': '流量 [l/min]',
    'Verbindungsabschluss': '接口堵头/消声器',
    'Zeichnungsgröße': '图纸尺寸',
    'Format': '格式',
    'Hochformat': '纵向',
    'Querformat': '横向',
    'Zeichenebenen': '绘图图层',
    'Ebene': '图层',
    'Bezeichnung': '名称',
    'Zeigen': '显示',
    'Bearbeiten': '编辑',
    'Ellipse': '椭圆',
    'Mittelpunkt x': '中心点 x',
    'Radius rx': '半径 rx',
    'Mittelpunkt y': '中心点 y',
    'Radius ry': '半径 ry',
    'Anfangswinkel': '起始角',
    'Endwinkel': '终止角',
    'Fläche füllen': '填充区域',
    'Linienstil': '线型',
    'Zeichenebene': '绘图图层',
    'Ventil konfigurieren': '配置换向阀',
    'Betätigung Links': '左侧驱动方式',
    'Betätigung Rechts': '右侧驱动方式',
    'Federrückgestellt': '弹簧复位',
    'Vorgesteuert': '先导控制',
    'Externe Versorgung': '外部供气',
    'Pneumatische Feder': '气动弹簧',
    'Muskelkraft': '人力驱动',
    'Mechanisch': '机械驱动',
    'Pneumatisch/\nElektrisch': '气动/\n电动',
    'Hydraulisch/\nElektrisch': '液压/\n电动',
    'Komponentenbezeichnung': '元件名称',
    'Ventilkörper': '阀体',
    'Reversibel': '可逆',
    'Initialstellung': '初始位置',
    'Links': '左',
    'Dominierendes Signal': '优先信号',
    'Rechts': '右',
    'Normal-Nenndurchfluss': '标准额定流量',
    'Spiegeln': '镜像',
    'Horizontal': '水平',
    'Vertikal': '垂直',
    'Weitere Parameter...': '更多参数...',
    'Berechnen...': '计算...',
    'Rechteck': '矩形',
    'Komponente - Eigenschaften': '元件属性',
    'Zustandsdiagramm': '状态图',
    'Anzeigeintervall': '显示区间',
    'Automatisch anpassen': '自动调整',
    'Letzte Werte': '最近数值',
    'Festes Intervall': '固定区间',
    'Sek.': '秒',
    'Sekunden': '秒',
    'Anfang': '开始',
    'Ende': '结束',
    'Protokolldatei': '日志文件',
    'Dateipfad': '文件路径',
    '  1 s': '  1 秒',
    ' 1/10 s': ' 1/10 秒',
    '1/100 s': '1/100 秒',
    '1/1000 s': '1/1000 秒',
    'Nur Zustandswechsel protokollieren': '仅记录状态变化',
    'Spalten': '列',
    'Kennung': '标识符',
    'Zustandsgröße': '状态量',
    'Zustandsgrößen': '状态量',
    'Linienstärke': '线宽',
    'Dünn': '细',
    'Dick': '粗',
    'Schaltkreis - Eigenschaften': '回路属性',
    'Bearbeiter': '作者',
    'Kunde': '客户',
    'Projekt - Eigenschaften': '项目属性',
    'Neue Komponentenbibliothek': '新建元件库',
    'Differenzdruckschalter': '压差开关',
    'Differenzdruck P1-P2': '压差 P1-P2',
    'Marke': '标号',
    'Marken': '标号',
    'Zugehörige Komponente im elektirschen Schatkreis:': '电气回路中的关联元件:',
    'Komponente': '元件',
    'Ansicht - Marken': '视图 - 标号',
    'Marken umrahmen': '边框显示标号',
    '&Mechanische Kopplung': '机械耦合(&M)',
    '&Elektrische Kopplung': '电气耦合(&E)',
    'Vakuumschaltkopf': '真空开关',
    'Solldruck': '设定压力',
    'Lampe': '指示灯',
    'Signalfarbe': '信号颜色',
    'Impulsventil': '脉冲阀（双稳态阀）',
    'Ruhestellung': '初始位置',
    '&Links': '左(&L)',
    '&Rechts': '右(&R)',
    'Eigenschaften': '属性',
    'Zylindertyp': '气缸类型',
    'Einfachwirkend (Ausfahren)': '单作用（伸出）',
    'Federrückstellung': '弹簧复位',
    'Einfachwirkend (Einfahren)': '单作用（缩回）',
    'Doppeltwirkend': '双作用',
    'Kolbenstangentyp': '活塞杆类型',
    'Eine Kolbenstange': '单活塞杆',
    'durchgehend': '双出杆',
    'Zwei Kolbenstangen': '双活塞杆',
    'Ohne Kolbenstange': '无杆气缸',
    'mit Magnetkupplung': '磁偶式',
    'mit Schlitten': '带滑台',
    'Endlagendämpfung': '终端缓冲',
    'einstellbar': '可调',
    'Abfrage': '位置检测',
    'Line': '管路/导线',
    'Leitungstyp': '管路类型',
    'Arbeitsleitung': '工作管路',
    'Steuerleitung': '控制管路',
    'Anschluss': '接口',
    'DBV': '溢流阀',
    'Kennlinie...': '特性曲线...',
    'bei Durchfluss': '在流量为',
    'Drosselventil': '节流阀',
    'Druckschalter': '压力开关',
    'Schaltdruck': '切换压力',
    'Druckreduzierventil': '减压阀',
    '3/2-Wege-Kipprollenventil': '两位三通单向滚轮杠杆阀',
    'Betätigung': '驱动',
    'Beim Au&sfahren': '伸出时(&E)',
    'Beim &Einfahren': '缩回时(&R)',
    'Schwenkzylinder': '摆动气缸',
    'Initialposition': '初始位置',
    'Schwenkwinkel': '摆动角度',
    'Schluckvolumen': '排量',
    'Reibung': '摩擦',
    'Trägheitsmoment': '转动惯量',
    'Externes Drehmoment': '外部扭矩',
    'Optionen - Klang': '选项 - 声音',
    'Klang aktivieren': '启用声音',
    '&Schalter/Taster': '开关/按钮(&S)',
    '&Relais': '继电器(&R)',
    '&Ventil': '阀(&V)',
    '&Zylinder': '气缸(&C)',
    '&Hörmelder': '蜂鸣器(&B)',
    'Optionen - Gitter': '选项 - 网格',
    'Gitterweite': '网格间距',
    'Grob': '粗',
    'Mittel': '中',
    'Fein': '细',
    'Punkte': '点',
    'Kreuze': '十字',
    'Linien': '线条',
    'Gitter &zeigen': '显示网格(&S)',
    'Optionen - Simulation': '选项 - 仿真',
    'Leitungsfarben': '管路/导线颜色',
    'Drucklos': '无压',
    'Druckführend': '带压',
    'Unterdruck': '真空',
    'Dampfdruck': '蒸汽压/气蚀压',
    'Stromdurchflossen': '通电',
    'Digital Lo': '数字低电平',
    'Digital Hi': '数字高电平',
    'Simulationsgeschwindigkeit': '仿真速度',
    'Echtzeit einhalten': '保持实时',
    'Maximale Geschwindigkeit': '最大速度',
    'Zeitlupe': '慢动作',
    'Markenbezeichner': '标号标识符',
    'Groß-/Kleinschreibung anzeigen': '显示大小写',
    'Groß-/Kleinschreibung unterscheiden': '区分大小写',
    'Digitaltechnik (Kompatibilität zur Siemens LOGO!Soft)': '数字技术（与 Siemens LOGO!Soft 兼容）',
    'Offene Digitaleingänge an AND, NAND und NOT auf Hi setzen': '将 AND、NAND 和 NOT 上悬空的数字输入设为高电平',
    'Warnung bei offenen Digitaleingängen ausgeben': '存在悬空数字输入时发出警告',
    'Priorität': '优先级',
    'Niedrig': '低',
    'Hoch': '高',
    'Zylinderbewegung': '气缸运动',
    'Hydraulik': '液压',
    'Warnung beim Erreichen des Dampfdrucks ausgeben': '达到蒸汽压时发出警告',
    'Relais': '继电器',
    'Relais mit Verzögerung': '延时继电器',
    'Verzögerungszeit': '延时时间',
    '(0..100 Sek.)': '(0..100 秒)',
    '(0.1..100 Sek.)': '(0.1..100 秒)',
    '(0..1000 Sek.)': '(0..1000 秒)',
    '(0,1..1000 Sek.)': '(0.1..1000 秒)',
    '(0..10 Impulse/Sek.)': '(0..10 脉冲/秒)',
    '(0..9999 Impulse)': '(0..9999 脉冲)',
    'Relais mit Zählvorrichtung': '计数继电器',
    'Zählerwert': '计数值',
    'Wegmaßstab': '位移标尺',
    'Position': '位置',
    'Entsperrbares Rückschlagventil': '液控单向阀',
    'Vorspanndruck': '开启压力',
    'Rückschlagventil mit Feder': '带弹簧单向阀',
    'Schlauch': '软管',
    'Länge': '长度',
    'Membranspeicher': '隔膜式蓄能器',
    'Speicher': '储气罐/蓄能器',
    'Ladezustand': '充气状态',
    'Stromregelventil': '调速阀',
    'Solldurchfluss': '设定流量',
    'Ausrichtung': '对齐',
    'Mitte': '居中',
    '&Schriftart...': '字体(&F)...',
    'Text umrahmen': '文本加框',
    'Maximaler Volumenstrom': '最大体积流量',
    'Pneumatischer Vorwärtszähler': '气动预置计数器',
    'Parameter einstellen': '参数设置',
    'max. Hub': '最大行程',
    'max. Gesamthub': '最大总行程',
    'Zwischenstellung': '中间位置',
    'Kolbendurchmesser': '活塞直径',
    'Kolbenstangendurchmesser': '活塞杆直径',
    'Einbauwinkel': '安装角度',
    'Bewegte Zylindermasse': '运动负载质量',
    'Abgeleitete Parameter': '派生参数',
    'Kolbenfläche': '活塞面积',
    'Ringfläche': '环形面积',
    '&Geschwindigkeit [m/s]': '速度 [m/s](&V)',
    '&Kraft [N]': '力 [N](&F)',
    'Zylinder': '气缸',
    '&Betätigungsmarken einrichten...': '设置行程标号(&L)...',
    'Optionen - Didaktik': '选项 - 教学',
    'Animationsgeschwindigkeit': '动画速度',
    'Langsam': '慢',
    'Schnell': '快',
    'Präsentation weiterschalten': '切换演示文稿',
    'Manuell': '手动',
    'Automatisch nach': '自动延时',
    '&Endloswiederholung': '循环播放(&L)',
    'Hydraulischer Anschluss': '液压接口',
    'Blindstopfen': '堵头',
    'Elektrischer Anschluss': '电气接口',
    'Spannung [V]': '电压 [V]',
    'Stromstärke [A]': '电流 [A]',
    'DDE-Input': 'DDE 输入',
    'FPC-Adresse': 'FPC 地址',
    'FPC-Adressierung': 'FPC 寻址',
    'Baugruppenadresse': '模块地址',
    'Wortadresse': '字地址',
    'Byteadresse': '字节地址',
    'Funktionsweise umkehren (Lo = 1)': '反转逻辑 (Lo = 1)',
    'Ansicht - Zustandsgrößen': '视图 - 状态量',
    'Keine': '无',
    'Ausgewählte': '所选',
    'Alle': '全部',
    'Taste': '按钮',
    'Geschwindigkeit v': '速度 v',
    'Kraft F': '力 F',
    'Druck p': '压力 p',
    'Durchfluss q': '流量 q',
    'Spannung U': '电压 U',
    'Stromstärke I ': '电流 I ',
    'Digitaler Anschluss': '数字接口',
    'Zustand': '状态',
    'Maßeinheiten einblenden': '显示单位',
    'Optionen - DDE-Verbindung': '选项 - DDE 连接',
    'Kommunikationseinstellungen': '通信设置',
    'Externe Kommunikation nicht freigeben': '禁用外部通信',
    'Direkte EasyPort-Verbindung': '直接 EasyPort 连接',
    'OPC verwenden': '使用 OPC',
    'DDE verwenden': '使用 DDE',
    'Puffern': '缓冲',
    'Synchron': '同步',
    'Server': '服务器',
    'Topic': '主题 (Topic)',
    'Stücklisten-Export': '物料清单导出',
    'Trennzeichen': '分隔符',
    'Tabulator': '制表符',
    'Semikolon': '分号',
    'Anderes:': '其他:',
    'Komponente Suchen': '查找元件',
    'Suchbegriffe (durch Komma oder Leerschritt getrennt)': '搜索词（以逗号或空格分隔）',
    'Übereinstimmung': '匹配度',
    'Exakt': '精确',
    'Ähnlich': '模糊',
    'Stückliste': '物料清单 (BOM)',
    'Auflistung': '列表方式',
    'Summenstückliste': '汇总物料清单',
    'Positionsstückliste': '明细物料清单',
    'Zeilen sortieren': '行排序',
    'Nicht sortieren': '不排序',
    'Kennung/Anzahl (Aufsteigend)': '标识/数量（升序）',
    'Kennung/Anzahl (Absteigend)': '标识/数量（降序）',
    'Komponentenbezeichnung (Aufsteigend)': '元件名称（升序）',
    'Komponentenbezeichnung (Absteigend)': '元件名称（降序）',
    'DXF-Import': 'DXF 导入',
    'Größenanpassung': '尺寸调整',
    'Originalgröße:': '原始尺寸:',
    'x-Size': 'x 尺寸',
    'y-Size': 'y 尺寸',
    'Skalierung': '缩放比例',
    'Objektgenerierung': '对象生成',
    'Jeder Block ist ein eigenes Objekt': '每个图块作为独立对象',
    'Gesamte Zeichnung ist ein Objekt': '整个图纸作为单一对象',
    'Nicht gruppierte Elemente ignorieren': '忽略未分组元素',
    'Schalter (Schließer)': '开关（常开触点）',
    'Endlagenschalter': '行程开关',
    'Grenztaster': '限位开关',
    'Endschalter-Rolle': '滚轮行程开关',
    'Reedkontakt': '干簧管开关',
    'Zustand einblenden [Lo/Hi]': '显示状态 [Lo/Hi]',
    'Digitaler Eingang': '数字输入',
    'Anschlussmarke': '接口标号',
    'Eingang direkt anschließen': '直接连接输入端',
    'Einschaltverzögerung': '接通延时',
    'Ein-/Ausschaltverzögerung': '接通/断开延时',
    'Frequenz-Schwellwertschalter': '频率阈值开关',
    'Einschaltfrequenz': '接通频率',
    'Ausschaltfrequenz': '断开频率',
    'Messintervall': '测量区间',
    'Zeitschaltuhr': '定时开关',
    'Einschalten nach': '接通时刻',
    'Ausschalten nach': '断开时刻',
    'Wiederholen alle': '重复周期',
    'Merker': '标志位/辅助继电器',
    'Initialzustand = Hi': '初始状态 = Hi',
    'OPC-Verknüpfung': 'OPC 连接',
    'OPC-Server': 'OPC 服务器',
    'Datenwort': '数据字',
    'Taktsufenbaustein': '步进模块',
    'Betätigungsmarken einrichten': '设置行程标号',
    'Zugehörige Komponenten': '关联元件',
    'Regler': '控制器',
    'Regelparameter': '控制参数',
    'Lagebeiwert K1': '位置系数 K1',
    'Geschwindigkeitsbeiwert K2': '速度系数 K2',
    'Beschleunigungsbeiwert K3': '加速度系数 K3',
    'Gesamtverstärkung': '总增益',
    'Stellgrößenoffset': '控制量偏置',
    'Bereichswahl': '范围选择',
    'Funktionsgenerator': '函数发生器',
    'Signalparameter': '信号参数',
    'Frequenz': '频率',
    'Amplitude': '幅值',
    'y-Versatz': 'y 偏置',
    'Konstant': '恒定',
    'Rechteck': '方波',
    'Rechteckförmig': '矩形',
    'Dreieckförmig': '三角形',
    'Sinus': '正弦波',
    'Dreieck': '三角波',
    'Profil bearbeiten...': '编辑曲线...',
    'Spannungsprofil': '电压曲线',
    '&Weg [mm]': '位移 [mm](&P)',
    '&Geschwindigkeit [m/s]': '速度 [m/s](&V)',
    '&Beschleunigung [m/s2]': '加速度 [m/s2](&A)',
    '&Kraft [N]': '力 [N](&F)',
    'Proportionalbeiwert KP': '比例系数 KP',
    'Integrierbeiwert KI': '积分系数 KI',
    'Differenzierbeiwert KD': '微分系数 KD',
    'Drucksensor': '压力传感器',
    'Komparator': '比较器',
    'Sollwertspannung': '设定电压',
    'Hysterese': '滞环',
    '&Druck [bar]': '压力 [bar](&P)',
    'Filter': '过滤器',
    'Bereich': '范围',
    'Hydraulischer Widerstand': '液阻',
    'Durchfluss': '流量',
    'Druckdifferenz': '压差',
    'Durchflusskoeffizient': '流量系数',
    'Drosselrückschlagventil': '单向节流阀',
    'Drossel': '节流阀',
    'Rückschlagventil': '单向阀',
    'Motor': '马达',
    'Vorwärtszähler': '加计数器',
    'Verzögerungsventil': '延时阀',
    'Wegeventil': '换向阀',
    'Einbauventil': '插装阀',
    'Ventiltyp': '阀类型',
    'Eine Wirkfläche': '单作用面积',
    'Zwei Wirkflächen': '双作用面积',
    'Parameter': '参数',
    'Fläche A': '面积 A',
    'Fläche B': '面积 B',
    'Wirkfläche': '作用面积',
    'Federdruck': '弹簧压力',
    'Druckanzeige': '压力指示器',
    'Umdrehungen': '转速',
    'Verdrängungsvolumen': '排量',
    'Maximaler Druck': '最大压力',
    'Leckage': '泄漏',
    'Gas-Vorspanndruck': '气体预充压力',
    'Polytropenexponent': '多变指数',
    'Rückschlagventil, entsperrbar': '可解锁单向阀',
    'Flächenverhältnis': '面积比',
    'Durchflussmesser': '流量计',
    'Anzeige': '显示',
    'Momentaner Durchfluss': '瞬时流量',
    'Durchgeflossene Gesamtmenge': '累计流量',
    'Gesamtvolumen': '总流量',
    'Externe Last': '外部负载',
    'Auswahl der Materialien': '材料选择',
    'Manuelle Eingabe': '手动输入',
    'Stahl auf Stahl': '钢对钢',
    'Gusseisen auf Gusseisen': '铸铁对铸铁',
    'Holz auf Holz': '木对木',
    'Stahl auf Holz': '钢对木',
    'Stahl auf Eis': '钢对冰',
    'Reifen auf Asphalt': '轮胎对沥青',
    'Haftreibungskoeffizient': '静摩擦系数',
    'Gleitreibungskoeffizient': '动摩擦系数',
    'Hinweis': '提示',
    'Bei der Berechnung der Reibkraft wird der Einbauwinkel berücksichtigt (siehe "Parameter einstellen").': '计算摩擦力时会考虑安装角度（见“参数设置”）。',
    'Messbereich': '测量范围',
    'Min.': '最小',
    'Max.': '最大',
    'Flusssensor': '流量传感器',
    'Bilddatei': '图像文件',
    'Externe Verknüpfung': '外部链接',
    'Im Hintergrund': '置于底层',
    'Im Vordergrund': '置于顶层',
    'Haftreibung': '静摩擦',
    'Reibung im Zylinder': '气缸内摩擦',
    'Materialkombination': '材料组合',
    'Reibung der bewegten Last': '运动负载摩擦',
    'Geschwindigkeitsabhängig': '与速度相关',
    'Geschwindigkeitsunabhängig': '与速度无关',
    'Gleitreibung': '动摩擦',
    'Wegmesssystem': '位移传感器',
    'Zylinder eingefahren': '气缸缩回',
    'Zylinder ausgefahren': '气缸伸出',
    'Leerlaufdrehzahl': '空载转速',
    'Drehmoment': '扭矩',
    'Klemmenbelegungsliste': '端子接线表',
    'Auswahl': '选择',
    'Optionen - Klemmenbelegungsliste': '选项 - 端子接线表',
    'Optimierung': '优化',
    'Übersichtiche Klemmenbelegung': '清晰端子布局',
    'Verringerte Klemmenanzahl': '减少端子数量',
    'Verdrahtung': '接线方式',
    'Logische Reihenfolge': '逻辑顺序',
    'Brücken bevorzugen': '优先短接桥接',
    'EasyPort-Verbindung': 'EasyPort 连接',
    'EasyPort-Zuordnung': 'EasyPort 映射',
    'Nur Verbindungen mit angeschlossenen EasyPorts anzeigen': '仅显示已连接 EasyPort 的连接',
    'Serielle Schnittstelle': '串口',
    'Modul': '模块',
    'Port-Nummer': '端口号',
    'Anschlussfarbe': '接线颜色',
    'Verbindung intakt': '连接正常',
    'Keine Verbindung': '未连接',
    'EasyPort-Einstellungen...': 'EasyPort 设置...',
    'Anlaufstrombegrenzer': '启动限流器',
    'Zeitdauer': '持续时间',
    'Strombegrenzung': '电流限制',
    'No zoom': '禁止缩放',
    'No Scroll': '禁止滚动',
    'Snap left': '左对齐吸附',
    'Snap right': '右对齐吸附',
    'Snap top': '顶对齐吸附',
    'Snap bottom': '底对齐吸附',
    'Attribs': '属性',
    'Action': '动作',
    'Tooltip': '工具提示',
    'Topmost': '置顶',
    'No Save': '禁止保存',
    'No Sim': '禁止仿真',
    'No Edit': '禁止编辑',
    'Zeit': '时间',
    'Loop': '循环',
    'Relativer Sprungstrom': '相对跃变电流',
    'Anschluss A': '接口 A',
    'Anschluss B': '接口 B',
    'Proportionalventil': '比例阀',
    'Steuerkante': '控制棱边',
    'Relative Überdeckung': '相对遮盖量',
    'Multipol': '多针插头',
    'Vorrang bei angeschlossener Hardware': '连接硬件时硬件优先',
    'Schritt': '步',
    'Typ': '类型',
    'Einfacher Schritt': '常规步',
    'Anfangsschritt': '初始步',
    'Makroschritt': '宏步',
    'Makroeingang': '宏入口步',
    'Makroausgang': '宏出口步',
    'Einschließender Schritt': '包含步',
    'Einschließender Anfangsschritt': '包含初始步',
    'Eingeschlossene Teil-GRAFCETs': '包含的子 GRAFCET',
    'Name': '名称',
    'Aktivierungsverbindung': '激活链接',
    'Teil-GRAFCET...': '子 GRAFCET...',
    'Transition': '转换条件',
    'Bedingung': '条件',
    'Variable...': '变量...',
    'Bezeichnung statt Formel anzeigen': '显示描述而非公式',
    'Verbindungskennzeichen/Zielhinweis': '源/目标连接标志',
    'Aktion': '动作',
    'Zuweisung': '连续赋值',
    'Einfache Aktion': '简单动作',
    'Bedingte Aktion': '条件动作',
    'Zuordnung': '分配/赋值',
    'Aktion bei Aktivierung': '激活时动作',
    'Aktion bei Deaktivierung': '失活时动作',
    'Aktion bei Ereignis': '事件触发动作',
    'Zwangssteuernder Befehl': '强制命令',
    'Bedingung/Ereignis': '条件/事件',
    'Variable/Ausgang': '变量/输出',
    'Befehl': '命令',
    'Schritte...': '步...',
    'Variablen': '变量',
    'Teil-GRAFCET': '子 GRAFCET',
    'GRAFCET-Variablen': 'GRAFCET 变量',
    'Eingänge': '输入',
    'Ausgänge': '输出',
    'Ansicht - GRAFCET': '视图 - GRAFCET',
    'Einstellung der einzelnen Elemente verwenden': '使用各元素单独设置',
    'Beschreibung, wenn vorhanden': '有描述时显示描述',
    'Immer Formel': '始终显示公式',
    'TimerP': '延时模块 P',
    'Druck [bar/MPa]': '压力 [bar/MPa]',
}

# Later refinements present in the shipped EXE dialogs. Kept as an update
# block so the original terminology table above remains easy to review.
PE_TRANS.update({
    '  1 s': '1 s',
    ' 1/10 s': '1/10 s',
    '1/100 s': '1/100 s',
    '1/1000 s': '1/1000 s',
    'Ausschaltverzögerung': '断开延时',
    '(-7..7 V  / \n 1,5..8,5 V)': '(-7..7 V / 1.5..8.5 V)',
    '(-7..7 V  /  1,5..8,5 V)': '(-7..7 V / 1.5..8.5 V)',
    'Volumen': '容积',
    'Druck einblenden': '显示压力',
    'Spannung': '电压',
})

FONT_MAP = {
    'MS Sans Serif': 'MS Shell Dlg',
}

# Dialog geometry needed after translation. These values were tuned against
# the shipped dialogs and used to live only in the finished DLLs, so a clean
# rebuild silently reverted them. Keys are (dll, dialog id, language); values
# map zero-based control index -> DIALOGEX geometry fields to replace.
DIALOG_LAYOUT_OVERRIDES = {
    # ad_dsd.dll: "Signal logic connection". Widen the three long Chinese
    # condition labels and the surrounding group box so captions fit.
    ('ad_dsd.dll', 144, 1031): {
        0: {'x': 28, 'cx': 120},
        1: {'x': 28, 'cx': 120},
        2: {'x': 28, 'cx': 120},
        3: {'x': 16, 'cx': 142},
    },
    # fdezopc.dll: "Add item". Widen the two right-column type labels
    # after adding Chinese suffixes.
    ('fdezopc.dll', 130, 1031): {
        7: {'cx': 95},
        8: {'cx': 95},
    },
    # fl_sim_p.exe: geometry tuned after translating the Chinese captions.
    # Without these values a clean rebuild clips or crowds dialog controls.
    ('fl_sim_p.exe', 136, 1031): {
        2: {'cx': 60},
        3: {'x': 101, 'cx': 45},
        6: {'cx': 60},
        7: {'x': 101, 'cx': 45},
        10: {'cx': 60},
        11: {'x': 101, 'cx': 45},
        14: {'cx': 60},
        15: {'x': 101, 'cx': 45},
        18: {'cx': 60},
        19: {'x': 101, 'cx': 45},
        22: {'cx': 60},
        23: {'x': 101, 'cx': 45},
        26: {'cx': 60},
        27: {'x': 101, 'cx': 45},
        30: {'cx': 60},
        31: {'x': 101, 'cx': 45},
        35: {'cx': 60},
        36: {'x': 275, 'cx': 53},
        38: {'cx': 60},
        39: {'x': 275, 'cx': 53},
        41: {'cx': 60},
        42: {'x': 275, 'cx': 53},
        44: {'cx': 60},
        45: {'x': 275, 'cx': 53},
        49: {'cx': 52},
    },
    ('fl_sim_p.exe', 146, 1031): {
        0: {'x': 205, 'cx': 54},
    },
    ('fl_sim_p.exe', 1538, 1031): {
        17: {'cx': 31},
        18: {'x': 265, 'cx': 25},
        20: {'x': 318, 'cx': 24},
        21: {'x': 343},
    },
    ('fl_sim_p.exe', 2021, 1031): {
        16: {'cx': 34},
        17: {'x': 265, 'cx': 40},
        18: {'x': 307, 'cx': 43},
        19: {'x': 352, 'cx': 48},
    },
    ('fl_sim_p.exe', 2052, 1031): {
        10: {'cx': 52},
    },
    ('fl_sim_p.exe', 2082, 1031): {
        0: {'cx': 82},
        1: {'x': 87},
        2: {'x': 118, 'cx': 50},
    },
    ('fl_sim_p.exe', 2084, 1031): {
        1: {'x': 28, 'cx': 116},
        2: {'x': 28, 'cx': 116},
    },
    ('fl_sim_p.exe', 2114, 1031): {
        18: {'cx': 18},
        44: {'cx': 18},
    },
    ('fl_sim_p.exe', 2756, 1031): {
        18: {'cx': 18},
        44: {'cx': 18},
    },
    ('fl_sim_p.exe', 2757, 1031): {
        13: {'cx': 18},
        30: {'cx': 73},
        31: {'x': 91, 'cx': 28},
    },
    ('fl_sim_p.exe', 2760, 1031): {
        2: {'x': 219, 'cx': 54},
    },
    ('fl_sim_p.exe', 2773, 1031): {
        1: {'cx': 78},
        2: {'x': 92},
        3: {'x': 124, 'cx': 96},
        5: {'cx': 78},
        6: {'x': 92},
        7: {'x': 124, 'cx': 96},
        9: {'cx': 78},
        10: {'x': 92},
        11: {'x': 124, 'cx': 96},
        13: {'cx': 78},
        14: {'x': 92},
        15: {'x': 124, 'cx': 96},
        17: {'cx': 78},
        18: {'x': 92},
        19: {'x': 124, 'cx': 96},
        21: {'x': 92, 'cx': 54},
        22: {'x': 152, 'cx': 46},
        26: {'cx': 78},
    },
    ('fl_sim_p.exe', 2776, 1031): {
        1: {'x': 10, 'cx': 72},
        2: {'x': 86},
        3: {'x': 118, 'cx': 102},
        5: {'x': 10, 'cx': 72},
        6: {'x': 86},
        7: {'x': 118, 'cx': 102},
        9: {'x': 10, 'cx': 72},
        10: {'x': 86},
        11: {'x': 118, 'cx': 102},
        13: {'x': 10, 'cx': 72},
        14: {'x': 86},
        15: {'x': 118, 'cx': 102},
        17: {'x': 10, 'cx': 72},
        18: {'x': 86, 'cx': 54},
        19: {'x': 146, 'cx': 46},
    },
    ('fl_sim_p.exe', 2785, 1031): {
        1: {'cx': 78},
        2: {'x': 92},
        3: {'x': 124, 'cx': 96},
        5: {'cx': 78},
        6: {'x': 92},
        7: {'x': 124, 'cx': 96},
        9: {'cx': 78},
        10: {'x': 92},
        11: {'x': 124, 'cx': 96},
        13: {'cx': 78},
        14: {'x': 92},
        15: {'x': 124, 'cx': 96},
        17: {'cx': 78},
        18: {'x': 92},
        19: {'x': 124, 'cx': 96},
        21: {'cx': 54},
    },
    ('fl_sim_p.exe', 2790, 1031): {
        2: {'cx': 45},
        3: {'x': 183, 'cx': 120},
    },
    ('fl_sim_p.exe', 2791, 1031): {
        2: {'cx': 45},
        3: {'x': 114, 'cx': 120},
    },
    ('fl_sim_p.exe', 2796, 1031): {
        1: {'x': 10, 'cx': 72},
        2: {'x': 86},
        3: {'x': 118, 'cx': 102},
        5: {'x': 10, 'cx': 72},
        6: {'x': 86},
        7: {'x': 118, 'cx': 102},
        9: {'x': 10, 'cx': 72},
        10: {'x': 86},
        11: {'x': 118, 'cx': 102},
        13: {'x': 10, 'cx': 72},
        14: {'x': 86},
        15: {'x': 118, 'cx': 102},
        18: {'cx': 55},
    },
    ('fl_sim_p.exe', 2830, 1031): {
        23: {'cx': 54},
        25: {'cx': 54},
        27: {'cx': 54},
    },
    ('fl_sim_p.exe', 2831, 1031): {
        14: {'cx': 54},
        16: {'cx': 54},
        18: {'cx': 54},
    },
}

def parse_pe_sections(data):
    e_lfanew = struct.unpack_from("<I", data, 0x3c)[0]
    num_sec = struct.unpack_from("<H", data, e_lfanew + 6)[0]
    opt_size = struct.unpack_from("<H", data, e_lfanew + 20)[0]
    sec_off = e_lfanew + 24 + opt_size
    file_align = struct.unpack_from("<I", data, e_lfanew + 24 + 36)[0]
    sec_align = struct.unpack_from("<I", data, e_lfanew + 24 + 32)[0]
    secs = []
    for i in range(num_sec):
        s_off = sec_off + i * 40
        s = data[s_off : s_off + 40]
        name = s[:8].rstrip(b"\x00").decode("ascii", "ignore")
        vs, va, rs, ra = struct.unpack_from("<4I", s, 8)
        secs.append({"idx": i, "off": s_off, "name": name, "vs": vs, "va": va, "rs": rs, "ra": ra})
    return e_lfanew, file_align, sec_align, secs

def extract_rsrc_entries(data, rsrc_sec):
    va0, rs0, ra0 = rsrc_sec["va"], rsrc_sec["rs"], rsrc_sec["ra"]
    rsrc = data[ra0 : ra0 + rs0]
    entries = []
    def walk(d_off, pids):
        nn, ni = struct.unpack_from("<HH", rsrc, d_off + 12)
        for idx in range(nn + ni):
            nid, off = struct.unpack_from("<II", rsrc, d_off + 16 + idx * 8)
            if nid & 0x80000000:
                noff = nid & 0x7fffffff
                slen = struct.unpack_from("<H", rsrc, noff)[0]
                key = rsrc[noff+2 : noff+2+slen*2].decode("utf-16le")
            else:
                key = nid
            if off & 0x80000000:
                walk(off & 0x7fffffff, pids + [key])
            else:
                drva, sz, cp, res = struct.unpack_from("<4I", rsrc, off)
                rel = drva - va0
                entries.append((pids + [key], rsrc[rel : rel + sz], cp, res))
    walk(0, [])
    return entries

def build_rsrc_section(rsrc_va, entries):
    # entries: list of ([type, id, lang], payload_bytes, cp, res)
    tree = {}
    for pids, payload, cp, res in entries:
        t, i, l = pids
        tree.setdefault(t, {}).setdefault(i, {})[l] = (payload, cp, res)

    def sort_keys(keys):
        named = sorted([k for k in keys if isinstance(k, str)])
        ids = sorted([k for k in keys if isinstance(k, int)])
        return named, ids

    # Count directory table size first
    t_named, t_ids = sort_keys(tree.keys())
    # We'll serialize directories breadth/depth first by calculating exact offsets
    names_set = set()
    data_list = []

    def measure_dir(node, depth):
        named, ids = sort_keys(node.keys())
        for k in named:
            names_set.add(k)
        sz = 16 + 8 * (len(named) + len(ids))
        sub_sz = 0
        if depth < 2:
            for k in named + ids:
                sub_sz += measure_dir(node[k], depth + 1)
        return sz + sub_sz

    total_dir_sz = measure_dir(tree, 0)
    # Place strings right after directories
    name_offsets = {}
    str_buf = bytearray()
    for s in sorted(names_set):
        while len(str_buf) % 2 != 0:
            str_buf.append(0)
        name_offsets[s] = total_dir_sz + len(str_buf)
        enc = s.encode("utf-16le")
        str_buf += struct.pack("<H", len(s)) + enc
    while (total_dir_sz + len(str_buf)) % 4 != 0:
        str_buf.append(0)

    # Count total leaves
    num_leaves = sum(len(langs) for id_map in tree.values() for langs in id_map.values())
    data_entries_off = total_dir_sz + len(str_buf)
    payloads_start = data_entries_off + num_leaves * 16

    dir_buf = bytearray(total_dir_sz)
    data_entry_buf = bytearray()
    payload_buf = bytearray()

    cur_dir_off = [0]
    def write_dir(node, depth):
        my_off = cur_dir_off[0]
        named, ids = sort_keys(node.keys())
        n_named, n_ids = len(named), len(ids)
        cur_dir_off[0] += 16 + 8 * (n_named + n_ids)
        struct.pack_into("<IIHHHH", dir_buf, my_off, 0, 0, 0, 0, n_named, n_ids)
        pos = my_off + 16
        for k in named + ids:
            nid = (0x80000000 | name_offsets[k]) if isinstance(k, str) else k
            if depth < 2:
                child_off = write_dir(node[k], depth + 1)
                struct.pack_into("<II", dir_buf, pos, nid, 0x80000000 | child_off)
            else:
                payload, cp, res = node[k]
                while (payloads_start + len(payload_buf)) % 4 != 0:
                    payload_buf.append(0)
                p_rva = rsrc_va + payloads_start + len(payload_buf)
                payload_buf.extend(payload)
                leaf_off = data_entries_off + len(data_entry_buf)
                data_entry_buf.extend(struct.pack("<4I", p_rva, len(payload), cp, res))
                struct.pack_into("<II", dir_buf, pos, nid, leaf_off)
            pos += 8
        return my_off

    write_dir(tree, 0)
    assert cur_dir_off[0] == total_dir_sz
    out = bytes(dir_buf) + bytes(str_buf) + bytes(data_entry_buf) + bytes(payload_buf)
    return out

def read_sz_or_ord_raw(buf, pos):
    w = struct.unpack_from("<H", buf, pos)[0]
    if w == 0xffff:
        return ("ord", struct.unpack_from("<H", buf, pos+2)[0], buf[pos:pos+4]), pos + 4
    elif w == 0x0000:
        return ("str", "", buf[pos:pos+2]), pos + 2
    end = pos
    while struct.unpack_from("<H", buf, end)[0] != 0:
        end += 2
    s = buf[pos:end].decode("utf-16le")
    return ("str", s, buf[pos:end+2]), end + 2

def tr_text(s):
    if s in PE_TRANS:
        return PE_TRANS[s]
    # Preserve things cleanly if trimmed
    st = s.strip()
    if st in PE_TRANS and s == st:
        return PE_TRANS[st]
    return s

def translate_dialog(buf, layout=None):
    sig, ver = struct.unpack_from("<HH", buf, 0)
    is_ex = (ver == 0xffff)
    hdr_sz = 26 if is_ex else 18
    out = bytearray(buf[:hdr_sz])
    if is_ex:
        style = struct.unpack_from("<I", buf, 12)[0]
        cdit = struct.unpack_from("<H", buf, 16)[0]
    else:
        style = struct.unpack_from("<I", buf, 0)[0]
        cdit = struct.unpack_from("<H", buf, 8)[0]
    pos = hdr_sz
    menu, pos = read_sz_or_ord_raw(buf, pos)
    cls, pos = read_sz_or_ord_raw(buf, pos)
    title, pos = read_sz_or_ord_raw(buf, pos)
    out += menu[2] + cls[2]
    t_str = tr_text(title[1]) if title[1] else title[1]
    out += t_str.encode("utf-16le") + b"\x00\x00"
    if style & 0x40:
        out += buf[pos:pos+2]
        pos += 2
        if is_ex:
            ex_meta = bytearray(buf[pos:pos+4])
            pos += 4
            out += ex_meta
        fnt, pos = read_sz_or_ord_raw(buf, pos)
        f_str = FONT_MAP.get(fnt[1], fnt[1])
        out += f_str.encode("utf-16le") + b"\x00\x00"
    layout = layout or {}
    for ci in range(cdit):
        pos = (pos + 3) & ~3
        while len(out) % 4 != 0:
            out.append(0)
        chdr = 24 if is_ex else 18
        control_header = bytearray(buf[pos:pos + chdr])
        if ci in layout:
            field_offsets = ({'x': 12, 'y': 14, 'cx': 16, 'cy': 18} if is_ex else
                             {'x': 8, 'y': 10, 'cx': 12, 'cy': 14})
            for field, value in layout[ci].items():
                struct.pack_into('<h', control_header, field_offsets[field], value)
        out += control_header
        pos += chdr
        ccls, pos = read_sz_or_ord_raw(buf, pos)
        ctext, pos = read_sz_or_ord_raw(buf, pos)
        out += ccls[2]
        if ctext[0] == "ord":
            out += ctext[2]
        else:
            cs = tr_text(ctext[1]) if ctext[1] else ctext[1]
            out += cs.encode("utf-16le") + b"\x00\x00"
        extra_cnt = struct.unpack_from("<H", buf, pos)[0]
        pos += 2
        out += struct.pack("<H", extra_cnt)
        if extra_cnt > 0:
            out += buf[pos:pos+extra_cnt]
            pos += extra_cnt
    return bytes(out)

def translate_menu(buf):
    pos = 4
    out = bytearray(buf[:4])
    def walk_m(p):
        while p + 2 <= len(buf):
            flags = struct.unpack_from("<H", buf, p)[0]
            out.extend(buf[p:p+2])
            p += 2
            is_popup = bool(flags & 0x10)
            is_end = bool(flags & 0x80)
            if not is_popup:
                out.extend(buf[p:p+2])
                p += 2
            end = p
            while struct.unpack_from("<H", buf, end)[0] != 0:
                end += 2
            text = buf[p:end].decode("utf-16le")
            p = end + 2
            t_str = tr_text(text) if text else text
            out.extend(t_str.encode("utf-16le") + b"\x00\x00")
            if is_popup:
                p = walk_m(p)
            if is_end:
                break
        return p
    walk_m(pos)
    return bytes(out)

def translate_strtab(buf, block_id):
    pos = 0
    out = bytearray()
    for i in range(16):
        slen = struct.unpack_from("<H", buf, pos)[0]
        pos += 2
        if slen > 0:
            s = buf[pos:pos+slen*2].decode("utf-16le")
            pos += slen*2
            t_str = tr_text(s)
            enc = t_str.encode("utf-16le")
            out += struct.pack("<H", len(t_str)) + enc
        else:
            out += b"\x00\x00"
    return bytes(out)

def patch_data_strings(data, patches):
    b = bytearray(data)
    for off, orig_bytes, zh_text in patches:
        assert b[off : off + len(orig_bytes)] == orig_bytes, f"Mismatch at {off}: {b[off:off+len(orig_bytes)]!r}"
        enc = zh_text.encode("gbk")
        assert len(enc) <= len(orig_bytes), f"Too long for slot at {off}: {zh_text!r} ({len(enc)} > {len(orig_bytes)})"
        b[off : off + len(orig_bytes)] = enc + b"\x00" * (len(orig_bytes) - len(enc))
    return bytes(b)

def align_up(v, a):
    return (v + a - 1) & ~(a - 1)

EXE_TEXT_PATCHES = [
    (
        '0x532ae6: 让语言槽 001 也进入 DBCS 安全截断分支',
        0x532ae6,
        bytes.fromhex('3d52030000'),
        bytes.fromhex('3d01000000'),
    ),
    (
        '0x543e50: 用 GBK 首字节扫描替换按高位字节奇偶性的判断',
        0x543e50,
        bytes.fromhex(
            '8b4c240433c0803900740e8a114180fa7f76014080390075f2250100008079054883c8fe40f7d81bc040c3'
            '9090909090'
        ),
        bytes.fromhex(
            '8b4c24048a1184d274134180fa8172f480fafe77ef803900740941ebe7b801000000c331c0c3'
            '90909090909090909090'
        ),
    ),
]

def apply_exe_text_patches(raw):
    """Apply the .text fixes to fl_sim_p.exe.

    - The font-height branch at 0x5329f0 is intentionally NOT changed: language
      slot 001 taking the 0xe branch makes this old build raise fatal error 98.
      The DBCS branch at 0x532ae6 is the one that controls trimming/ellipsis.
    - Folder bar titles need no additional .text patch.  With the library
      rebuilt from sym\\**\\pos.txt, the folder 'description' property already
      contains the translated text and the bar draw falls back to it.
    """
    b = bytearray(raw)
    e_lfanew, _, _, secs = parse_pe_sections(raw)
    image_base = struct.unpack_from('<I', raw, e_lfanew + 24 + 28)[0]
    for desc, va, old, new in EXE_TEXT_PATCHES:
        rva = va - image_base
        sec = next(s for s in secs if s['va'] <= rva < s['va'] + max(s['vs'], s['rs']))
        off = sec['ra'] + (rva - sec['va'])
        assert b[off:off + len(old)] == old, f'exe text patch mismatch at 0x{va:08x}: {desc}'
        assert len(new) <= len(old), f'exe text patch too long at 0x{va:08x}'
        b[off:off + len(new)] = new
        print(f'fl_sim_p.exe .text patch: {desc} @ 0x{va:08x}')
    return bytes(b)

def patch_pe(fname, data_patches=None, text_patch_fn=None):
    src_path = os.path.join(BACKUP_BIN, fname)
    dst_path = os.path.join(OUT_BIN, fname)
    with open(src_path, "rb") as f:
        raw = f.read()

    if data_patches:
        raw = patch_data_strings(raw, data_patches)
    if text_patch_fn is not None:
        raw = text_patch_fn(raw)

    e_lfanew, file_align, sec_align, secs = parse_pe_sections(raw)
    rsrc_va_dir = struct.unpack_from("<I", raw, e_lfanew + 24 + 96 + 16)[0]
    rsrc_sec = next(s for s in secs if s["name"] == ".rsrc" or s["va"] == rsrc_va_dir)

    orig_entries = extract_rsrc_entries(raw, rsrc_sec)
    new_entries = []
    tr_cnt = 0
    for pids, payload, cp, res in orig_entries:
        rtype, rid, lang = pids
        if rtype == 5:
            np = translate_dialog(payload, DIALOG_LAYOUT_OVERRIDES.get((fname, rid, lang)))
            if np != payload: tr_cnt += 1
        elif rtype == 4:
            np = translate_menu(payload)
            if np != payload: tr_cnt += 1
        elif rtype == 6:
            np = translate_strtab(payload, rid)
            if np != payload: tr_cnt += 1
        else:
            np = payload
        new_entries.append((pids, np, cp, res))

    new_rsrc = build_rsrc_section(rsrc_sec["va"], new_entries)
    new_vs = len(new_rsrc)
    orig_rs = rsrc_sec["rs"]
    is_last = (rsrc_sec["idx"] == len(secs) - 1)
    assert new_vs <= orig_rs or is_last, f"{fname}: new .rsrc {new_vs} > orig_rs {orig_rs} and not last section!"

    out = bytearray(raw)
    if new_vs <= orig_rs:
        padded = new_rsrc + b"\x00" * (orig_rs - new_vs)
        ra = rsrc_sec["ra"]
        out[ra : ra + orig_rs] = padded
        # IMPORTANT: keep the original .rsrc VirtualSize and resource
        # data-directory size.  The rebuilt tree fits inside the original
        # section, and shrinking the header makes the page-rounded end of
        # .rsrc fall short of the next section (.reloc).  Windows rejects such
        # an image with STATUS_INVALID_IMAGE_FORMAT (0xC000007B), which shows
        # up as "fl_sim_p.exe - 损坏的映像" naming the patched DLL.
        # For a last section (.rsrc in fl_sim_p.exe) the original size also
        # keeps SizeOfImage consistent with the section layout.
    else:
        # Grow last section if ever needed
        new_rs = align_up(new_vs, file_align)
        ra = rsrc_sec["ra"]
        out = out[:ra] + new_rsrc + b"\x00" * (new_rs - new_vs)
        struct.pack_into("<I", out, rsrc_sec["off"] + 8, new_vs)
        struct.pack_into("<I", out, rsrc_sec["off"] + 16, new_rs)
        struct.pack_into("<I", out, e_lfanew + 24 + 96 + 20, new_vs)
        new_img_sz = align_up(rsrc_sec["va"] + new_vs, sec_align)
        struct.pack_into("<I", out, e_lfanew + 24 + 56, new_img_sz)

    with open(dst_path, "wb") as f:
        f.write(out)

    # Verify re-parse of written PE
    with open(dst_path, "rb") as f:
        chk = f.read()
    _, _, _, chk_secs = parse_pe_sections(chk)
    chk_rsrc = next(s for s in chk_secs if s["name"] == ".rsrc")
    chk_entries = extract_rsrc_entries(chk, chk_rsrc)
    assert len(chk_entries) == len(orig_entries)
    print(f"{fname}: patched {tr_cnt} rsrc items, .rsrc {rsrc_sec['vs']} -> {new_vs} (raw={orig_rs}), verified {len(chk_entries)} entries")

EXE_DATA_PATCHES = [
    (1862028, b"Plot value", "绘图值"),
    # Keep the shipped argument order (Module first, then Error Code); this is
    # the wording embedded in the finalized EXE and avoids reverting it.
    (1870176, b"Error Code %ld in Module %d%03d|%s", "模块 %d%03d 错误代码 %ld|%s"),
    (1893280, b"Module %ld  -  Port %ld", "模块 %ld  -  端口 %ld"),
    (1893304, b"Module %ld  -  Analog", "模块 %ld  -  模拟量"),
    # Keep DIN/US paper size codes clear and clean, fit within original length
    (1890840, b"US A (Letter): 8.5 x 11 in", "US A (信纸): 8.5 x 11 in"),
]

FDEZOPC_DATA_PATCHES = [
    (135396, b"Item ausw\xe4hlen", "选择数据项"),
    (135412, b"Choose Item", "选择数据项"),
    (135424, b"Items ausw\xe4hlen:", "选择数据项:"),
    (135444, b"Browse items:", "浏览数据项:"),
    (135460, b"Item Name", "项目名称"),
    (135472, b"Zugriffs Pfad", "访问路径"),
    (135488, b"Access Path", "访问路径"),
    (135524, b"Browsing not supported", "不支持浏览"),
    (135660, b"Unknown Error.", "未知错误。"),
    (135676, b"OPC Server failed GetErrorString.", "OPC 服务器 GetErrorString 失败"),
    (135760, b"Sync Read: ", "同步读取: "),
    (135808, b" (uncertain)", " (不确定)"),
    (135881, b"No data notifications will take place", "将不会产生数据通知"),
]

if __name__ == "__main__":
    patch_pe("fl_sim_p.exe", EXE_DATA_PATCHES, apply_exe_text_patches)
    patch_pe("ad_dsd.dll")
    patch_pe("AdMoSim.dll")
    patch_pe("fdezopc.dll", FDEZOPC_DATA_PATCHES)
