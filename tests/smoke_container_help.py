"""Exercise the Bot's Markdown-to-PNG path in the Debian container."""

import asyncio
from io import BytesIO

from PIL import Image

from yuiChyan import create_instance
from yuiChyan.resources import get_browser
from yuiChyan.util.chart_generator import generate_image_from_markdown


async def smoke(app):
    async with app.test_app():
        markdown = '# 优衣酱帮助 🤖\n\n| 命令 | 说明 |\n| --- | --- |\n'
        markdown += ''.join(f'| 指令 {i} | 中文说明 🤖 |\n' for i in range(60))
        async with app.app_context():
            png = await generate_image_from_markdown(markdown)
        with Image.open(BytesIO(png)) as image:
            assert image.format == 'PNG' and image.height > 1000, image.size
            image.load()
            print(f'Help image rendered: {image.width}x{image.height}')

        page = await get_browser().new_page()
        try:
            await page.set_content('<p lang="zh-CN" id="cjk">中文帮助</p><p id="emoji">🤖</p>')
            await page.evaluate('document.fonts.ready.then(() => true)')
            session = await page.context.new_cdp_session(page)
            await session.send('DOM.enable')
            await session.send('CSS.enable')
            document = await session.send('DOM.getDocument')
            for selector, family in (('#cjk', 'WenQuanYi Zen Hei'), ('#emoji', 'Noto Color Emoji')):
                node = await session.send('DOM.querySelector', {'nodeId': document['root']['nodeId'], 'selector': selector})
                result = await session.send('CSS.getPlatformFontsForNode', {'nodeId': node['nodeId']})
                used = {font['familyName'] for font in result['fonts'] if font['glyphCount']}
                assert any(family in name for name in used), (selector, used)
                print(f'{selector} uses {family}')
        finally:
            await page.close()


if __name__ == '__main__':
    asyncio.run(smoke(create_instance().server_app))
