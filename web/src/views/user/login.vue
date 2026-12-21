<template>
    <div style="background-color: #eeeeee;width: 100%;height: 100vh;">
        <div class="login-box">
            <p>Login</p>
            <form>
                <div class="user-box">
                    <input required="" name="" type="text" v-model="formData.username">
                    <label>Username</label>
                </div>
                <div class="user-box">
                    <input required="" name="" type="password" v-model="formData.password">
                    <label>Password</label>
                </div>
                <a href="#" @click="submitLogin">
                    <span></span>
                    <span></span>
                    <span></span>
                    <span></span>
                    Submit
                </a>
            </form>
            <p>Don't have an account? <a href="" class="a2">Sign up!</a></p>
        </div>

        <!-- 仍在使用出厂默认密码 admin/admin 时的提示弹窗 -->
        <div v-if="showDefaultPwdModal" class="pwd-mask">
            <div class="pwd-modal">
                <h3>您正在使用默认密码</h3>
                <p class="pwd-warn">
                    当前账号仍是出厂默认密码 admin/admin，任何人都能直接登录，建议立即修改。
                </p>
                <div class="pwd-field">
                    <label>原密码</label>
                    <input type="password" v-model="pwdForm.old_password" placeholder="请输入原密码">
                </div>
                <div class="pwd-field">
                    <label>新密码</label>
                    <input type="password" v-model="pwdForm.new_password" placeholder="至少 6 位">
                </div>
                <div class="pwd-field">
                    <label>确认新密码</label>
                    <input type="password" v-model="pwdForm.confirm_password" placeholder="请再次输入新密码"
                           @keyup.enter="submitDefaultPassword">
                </div>
                <p v-if="pwdError" class="pwd-error">{{ pwdError }}</p>
                <div class="pwd-actions">
                    <a href="#" class="pwd-skip" @click.prevent="skipDefaultPassword">稍后修改</a>
                    <a href="#" class="pwd-submit" @click.prevent="submitDefaultPassword">
                        {{ changingPassword ? '提交中...' : '立即修改' }}
                    </a>
                </div>
            </div>
        </div>
    </div>
</template>

<script>
    export default {
        name: 'login',
        data() {
            return {
                formData: {
                    username: '',
                    password: ''
                },
                // 默认密码提示弹窗
                showDefaultPwdModal: false,
                changingPassword: false,
                pwdError: '',
                pwdForm: {
                    old_password: '',
                    new_password: '',
                    confirm_password: ''
                }
            }
        },
        methods: {
            submitLogin() {
                this.$api.Task.login(this.formData).then((res) => {
                    this.setCookie('AUTHORIZATION', 'jwt ' + res.token, 7)
                    // 登录后检查是否仍在使用出厂默认口令
                    this.$api.Task.loginInfo().then((profile) => {
                        if (profile && profile.is_default_password) {
                            this.showDefaultPwdModal = true
                        } else {
                            this.$router.push({name: 'home'})
                        }
                    }).catch(() => {
                        this.$router.push({name: 'home'})
                    })
                })
            },
            skipDefaultPassword() {
                this.showDefaultPwdModal = false
                this.$router.push({name: 'home'})
            },
            submitDefaultPassword() {
                if (this.changingPassword) return
                const oldPassword = this.pwdForm.old_password
                const newPassword = this.pwdForm.new_password
                if (!oldPassword || !newPassword) {
                    this.pwdError = '请填写原密码和新密码'
                    return
                }
                if (newPassword.length < 6) {
                    this.pwdError = '新密码至少 6 位'
                    return
                }
                if (newPassword !== this.pwdForm.confirm_password) {
                    this.pwdError = '两次输入的新密码不一致'
                    return
                }
                this.pwdError = ''
                this.changingPassword = true
                this.$api.user.changePassword({
                    old_password: oldPassword,
                    new_password: newPassword
                }).then((res) => {
                    if (res && res.result) {
                        this.showDefaultPwdModal = false
                        this.$router.push({name: 'home'})
                    } else {
                        this.pwdError = (res && res.message) || '修改失败'
                    }
                }).catch((error) => {
                    this.pwdError = (error && error.message) || '修改失败'
                }).finally(() => {
                    this.changingPassword = false
                })
            }
        }
    }
</script>

<style scoped>
.pwd-mask {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, .45);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 2000;
}

.pwd-modal {
    width: 420px;
    max-width: 92vw;
    background: #fff;
    border-radius: 6px;
    padding: 24px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, .25);
}

.pwd-modal h3 {
    margin: 0 0 10px;
    font-size: 1.15rem;
    color: #465e65;
}

.pwd-warn {
    margin: 0 0 16px;
    color: #c0392b;
    font-size: .875rem;
    line-height: 1.5;
}

.pwd-field {
    margin-bottom: 12px;
}

.pwd-field label {
    display: block;
    font-size: .8rem;
    color: #666;
    margin-bottom: 4px;
}

.pwd-field input {
    width: 100%;
    box-sizing: border-box;
    padding: 8px 10px;
    border: 1px solid #ccc;
    border-radius: 4px;
    font-size: .875rem;
}

.pwd-error {
    color: #c0392b;
    font-size: .8rem;
    margin: 0 0 8px;
}

.pwd-actions {
    display: flex;
    justify-content: flex-end;
    gap: 16px;
    margin-top: 16px;
    font-size: .875rem;
}

.pwd-skip {
    color: #888;
}

.pwd-submit {
    color: #2b6cb0;
    font-weight: 600;
}

.login-box {
    position: absolute;
    top: 50%;
    left: 50%;
    width: 400px;
    padding: 40px;
    margin: 20px auto;
    transform: translate(-50%, -55%);
    background: rgba(255, 255, 255, .9);
    box-sizing: border-box;
    box-shadow: 0 15px 25px rgba(0, 0, 0, .6);
    border-radius: 10px;
}

.login-box p:first-child {
    margin: 0 0 30px;
    padding: 0;
    color: #465e65;
    text-align: center;
    font-size: 1.5rem;
    font-weight: bold;
    letter-spacing: 1px;
}

.login-box .user-box {
    position: relative;
}

.login-box .user-box input {
    width: 100%;
    padding: 10px 0;
    font-size: 16px;
    color: #8c8c8c;
    margin-bottom: 30px;
    border: none;
    border-bottom: 1px solid #465e65;
    outline: none;
    background: transparent;
}

.login-box .user-box label {
    position: absolute;
    top: 0;
    left: 0;
    padding: 10px 0;
    font-size: 16px;
    color: #465e65;
    pointer-events: none;
    transition: .5s;
}

.login-box .user-box input:focus ~ label,
.login-box .user-box input:valid ~ label {
    top: -20px;
    left: 0;
    color: #465e65;
    font-size: 12px;
}

.login-box form a {
    position: relative;
    display: inline-block;
    padding: 10px 20px;
    font-weight: bold;
    color: #fff;
    font-size: 16px;
    text-decoration: none;
    text-transform: uppercase;
    overflow: hidden;
    transition: .5s;
    margin-top: 40px;
    letter-spacing: 3px;
    width: 100%;
    text-align: center;
    background: #465e65;
}

.login-box a:hover {
    background: #465e65;
    color: #465e65;
    border-radius: 5px;
}

.login-box a span {
    position: absolute;
    display: block;
}

.login-box a span:nth-child(1) {
    top: 0;
    left: -100%;
    width: 100%;
    height: 2px;
    background: linear-gradient(90deg, transparent, #fff);
    animation: btn-anim1 1.5s linear infinite;
}

@keyframes btn-anim1 {
    0% {
        left: -100%;
    }

    50%, 100% {
        left: 100%;
    }
}

.login-box a span:nth-child(2) {
    top: -100%;
    right: 0;
    width: 2px;
    height: 100%;
    background: linear-gradient(180deg, transparent, #fff);
    animation: btn-anim2 1.5s linear infinite;
    animation-delay: .375s;
}

@keyframes btn-anim2 {
    0% {
        top: -100%;
    }

    50%, 100% {
        top: 100%;
    }
}

.login-box a span:nth-child(3) {
    bottom: 0;
    right: -100%;
    width: 100%;
    height: 2px;
    background: linear-gradient(270deg, transparent, #fff);
    animation: btn-anim3 1.5s linear infinite;
    animation-delay: .75s;
}

@keyframes btn-anim3 {
    0% {
        right: -100%;
    }

    50%, 100% {
        right: 100%;
    }
}

.login-box a span:nth-child(4) {
    bottom: -100%;
    left: 0;
    width: 2px;
    height: 100%;
    background: linear-gradient(360deg, transparent, #fff);
    animation: btn-anim4 1.5s linear infinite;
    animation-delay: 1.125s;
}

@keyframes btn-anim4 {
    0% {
        bottom: -100%;
    }

    50%, 100% {
        bottom: 100%;
    }
}

.login-box p:last-child {
    color: #aaa;
    font-size: 14px;
}

.login-box a.a2 {
    color: #465e65;
    text-decoration: none;
}

.login-box a.a2:hover {
    background: transparent;
    color: #aaa;
    border-radius: 5px;
}
</style>
