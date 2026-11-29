const path = require('path');
const MiniCssExtractPlugin = require('mini-css-extract-plugin');

module.exports = (env, argv) => {
    const isProd = argv.mode === 'production';

    return {
        entry: {
            main: './frontend/src/index.js',
        },
        output: {
            // Django picks this up via STATICFILES_DIRS -> {% static 'bundle/main.css' %}
            path: path.resolve(__dirname, 'frontend/dist/bundle'),
            filename: '[name].js',
            clean: true,
        },
        devtool: isProd ? false : 'source-map',
        module: {
            rules: [
                {
                    test: /\.s[ac]ss$/i,
                    use: [
                        MiniCssExtractPlugin.loader,
                        'css-loader',
                        {
                            loader: 'sass-loader',
                            options: {
                                sassOptions: {
                                    loadPaths: [path.resolve(__dirname, 'frontend/src/scss')],
                                    style: isProd ? 'compressed' : 'expanded',
                                },
                            },
                        },
                    ],
                },
            ],
        },
        plugins: [
            new MiniCssExtractPlugin({ filename: '[name].css' }),
        ],
    };
};
