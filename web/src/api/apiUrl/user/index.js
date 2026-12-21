import {GET, POST, reUrl} from '../../axiosconfig/axiosconfig'

export default {
    // 获取用户信息（含 is_default_password 标记）
    getUserInfo: function (params) {
        return GET(reUrl + '/user/info/', params)
    },

    // 修改当前登录用户密码
    changePassword: function (params) {
        return POST(reUrl + '/user/change_password/', params)
    }
}
